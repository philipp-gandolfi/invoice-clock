"""interest: statutory interest per invoice for the texas profile, with its rate and source."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from invoice_clock import texas
from invoice_clock.check import CheckResult
from invoice_clock.contract import TEXAS, parse_date


@dataclass(frozen=True)
class InterestLine:
    """One invoice paid or still open after the statutory period, and its interest."""

    line: int
    record_id: str
    payer_unit: str
    currency: str
    amount: Decimal
    start: date
    start_field: str
    last_on_time: date
    end: date
    open: bool
    days_late: int
    rate: texas.Rate | None
    interest: Decimal | None
    recorded: Decimal | None


@dataclass
class InterestResult:
    """Every row of a texas export sorted into one group, and the late invoices priced."""

    check: CheckResult
    as_of: date | None
    lines: list[InterestLine] = field(default_factory=list)
    on_time: int = 0
    open_within: int = 0
    open_unaged: int = 0
    disputed: int = 0
    left_out: int = 0

    @property
    def paid_late(self) -> list[InterestLine]:
        return [line for line in self.lines if not line.open]

    @property
    def open_late(self) -> list[InterestLine]:
        return [line for line in self.lines if line.open]

    def totals(self, lines: list[InterestLine]) -> dict[str, tuple[Decimal, Decimal]]:
        """Currency -> (amount, interest) for the lines with a rate on file."""
        sums: dict[str, list[Decimal]] = defaultdict(lambda: [Decimal(0), Decimal(0)])
        for line in lines:
            sums[line.currency][0] += line.amount
            if line.interest is not None:
                sums[line.currency][1] += line.interest
        return {currency: (pair[0], pair[1]) for currency, pair in sorted(sums.items())}

    def rates_used(self) -> list[tuple[texas.Rate, int]]:
        counts: dict[int, int] = defaultdict(int)
        found: dict[int, texas.Rate] = {}
        for line in self.lines:
            if line.rate is not None:
                counts[line.rate.fiscal_year] += 1
                found[line.rate.fiscal_year] = line.rate
        return [(found[year], counts[year]) for year in sorted(found)]

    @property
    def without_rate(self) -> int:
        return sum(1 for line in self.lines if line.rate is None)


def statutory_interest(result: CheckResult, as_of: date | None = None) -> InterestResult:
    """Price every late, undisputed invoice; open invoices accrue to as_of (or the export date).

    Rows with an error in check or an anchor date outside the reporting window are left out,
    as in measure. A dispute notice keeps a row out of the interest total: § 2251.042 makes the
    interest depend on how the dispute is resolved.
    """
    export = result.export
    if export.profile.name != TEXAS:
        raise ValueError("--interest needs a file with the texas profile (# profile: texas)")
    if as_of is None:
        as_of = export.export_date
    priced = InterestResult(result, as_of)
    left_out = result.lines_left_out()
    for row in export.rows:
        if row.line in left_out:
            priced.left_out += 1
            continue
        if parse_date(row.get("dispute_notice_date")) is not None:
            priced.disputed += 1
            continue
        clock = texas.clock(row, result.overdue_day)
        amount = texas.parse_money(row.get("amount"))
        if clock is None or amount is None:  # pragma: no cover - check reports these as errors
            priced.left_out += 1
            continue
        paid = parse_date(row.get("paid_date"))
        if paid is None and as_of is None:
            priced.open_unaged += 1
            continue
        end = paid if paid is not None else as_of
        assert end is not None
        late = texas.days_late(clock, end)
        if not late:
            if paid is not None:
                priced.on_time += 1
            else:
                priced.open_within += 1
            continue
        rate = texas.rate_for(clock, result.rates)
        priced.lines.append(
            InterestLine(
                line=row.line,
                record_id=row.get("record_id"),
                payer_unit=row.get("payer_unit"),
                currency=row.get("currency"),
                amount=amount,
                start=clock.start,
                start_field=clock.start_field,
                last_on_time=clock.last_on_time,
                end=end,
                open=paid is None,
                days_late=late,
                rate=rate,
                interest=texas.statutory_interest(amount, rate.percent, late) if rate else None,
                recorded=texas.parse_money(row.get("interest_paid")),
            )
        )
    priced.lines.sort(key=lambda line: (-line.days_late, line.line))
    return priced
