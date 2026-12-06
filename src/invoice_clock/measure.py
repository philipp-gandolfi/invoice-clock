"""measure: days for each stretch of the invoice clock, each number labeled."""

from __future__ import annotations

import math
import statistics
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from invoice_clock import texas
from invoice_clock.check import CheckResult
from invoice_clock.contract import PASS_THROUGH, TEXAS, Export, Row, parse_date

EXPORT_DATE = "export_date"
#: Not a column: the latest of goods received, service completed and invoice received.
CLOCK_START = "clock_start"


@dataclass(frozen=True)
class Segment:
    """One stretch of the clock, from one date to a later one."""

    name: str
    start: str
    end: str
    meaning: str
    profiles: tuple[str, ...]
    open_only: bool = False


SEGMENTS: tuple[Segment, ...] = (
    Segment(
        "intake",
        "invoice_date",
        "received_date",
        "invoice date to complete invoice received",
        ("payer", TEXAS),
    ),
    Segment(
        "review",
        "received_date",
        "approved_date",
        "received to approved, where approved_date exists",
        ("payer", TEXAS),
    ),
    Segment(
        "handoff",
        "approved_date",
        "finance_received_date",
        "approved to receipt in finance, where approved_date exists",
        ("payer", TEXAS),
    ),
    Segment(
        "finance",
        "finance_received_date",
        "paid_date",
        "receipt in finance to payment",
        ("payer", TEXAS),
    ),
    Segment(
        "department",
        "received_date",
        "finance_received_date",
        "complete invoice received to receipt in finance",
        ("payer", TEXAS),
    ),
    Segment(
        "total",
        "received_date",
        "paid_date",
        "complete invoice received to payment",
        ("payer", TEXAS),
    ),
    Segment(
        "vendor_wait",
        "invoice_date",
        "paid_date",
        "the vendor's wait: invoice date to payment",
        ("payer", "vendor", PASS_THROUGH, TEXAS),
    ),
    Segment(
        "open_age",
        "invoice_date",
        EXPORT_DATE,
        "open invoices: invoice date to export date",
        ("vendor", PASS_THROUGH, TEXAS),
        open_only=True,
    ),
)
SEGMENTS += (
    Segment(
        "statutory",
        CLOCK_START,
        "paid_date",
        "latest of goods received, service completed and invoice received, to payment",
        (TEXAS,),
    ),
    Segment(
        "statutory_open",
        CLOCK_START,
        EXPORT_DATE,
        "open invoices: the same start, to the export date",
        (TEXAS,),
        open_only=True,
    ),
)
SEGMENTS += (
    Segment(
        "provider_submission",
        "service_period_end",
        "submitted_date",
        "service period end to actual provider submission",
        (PASS_THROUGH,),
    ),
    Segment(
        "intermediary_review",
        "submitted_date",
        "funder_invoice_date",
        "provider submission to linked reimbursement request",
        (PASS_THROUGH,),
    ),
    Segment(
        "funder_wait",
        "funder_invoice_date",
        "funder_paid_date",
        "linked request date to funder payment",
        (PASS_THROUGH,),
    ),
    Segment(
        "intermediary_payment",
        "funder_paid_date",
        "paid_date",
        "linked reimbursement receipt to provider settlement",
        (PASS_THROUGH,),
    ),
    Segment(
        "submission_lateness",
        "submission_due_date",
        "submitted_date",
        "scheduled submission due date to actual submission, signed",
        (PASS_THROUGH,),
    ),
    Segment(
        "advance_lateness",
        "advance_due_date",
        "advance_date",
        "scheduled provider advance to actual provider advance, signed",
        (PASS_THROUGH,),
    ),
)


@dataclass(frozen=True)
class SegmentStats:
    """The numbers for one stretch, and what they measure.

    The rows a stretch applies to add up to n + no_date + excluded: n rows measured,
    no_date rows without an error that lack a date the stretch needs, and excluded rows
    left out for an error in check or an anchor date outside the reporting window.
    """

    segment: Segment
    group: str | None
    basis: str
    n: int
    no_date: int
    excluded: int
    median: float | None
    p90: int | None
    within_30: float | None

    @property
    def label(self) -> str:
        return (
            f"{self.segment.name}: {self.segment.start} -> {self.segment.end}, "
            f"{self.basis} days, n={self.n}, no date={self.no_date}, left out={self.excluded}"
        )


def business_days(start: date, end: date, holidays: frozenset[date] = frozenset()) -> int:
    """Weekdays after start up to and including end, without holidays. Constant time."""
    if end < start:
        return -business_days(end, start, holidays)
    weeks, extra = divmod((end - start).days, 7)
    count = weeks * 5
    first = start.weekday()
    count += sum(1 for step in range(1, extra + 1) if (first + step) % 7 < 5)
    count -= sum(1 for day in holidays if start < day <= end and day.weekday() < 5)
    return count


def days_between(
    start: date, end: date, basis: str, holidays: frozenset[date] = frozenset()
) -> int:
    if basis == "business":
        return business_days(start, end, holidays)
    return (end - start).days


def percentile(values: list[int], share: float) -> int:
    """Nearest-rank percentile: the smallest value with at least `share` of values at or below."""
    ordered = sorted(values)
    rank = max(1, math.ceil(share * len(ordered)))
    return ordered[rank - 1]


def applicable(export: Export) -> list[Segment]:
    return [segment for segment in SEGMENTS if export.profile.name in segment.profiles]


def measure(
    result: CheckResult,
    *,
    basis: str = "calendar",
    holidays: frozenset[date] = frozenset(),
    group_by: str | None = None,
) -> list[SegmentStats]:
    """Compute every stretch that applies to the export's profile, overall and per group."""
    if basis not in ("calendar", "business"):
        raise ValueError("basis must be calendar or business")
    export = result.export
    bad_lines = result.lines_left_out()
    groups: list[tuple[str | None, list[Row]]] = [(None, export.rows)]
    if group_by:
        names = sorted({row.get(group_by) or "(blank)" for row in export.rows})
        groups += [
            (name, [row for row in export.rows if (row.get(group_by) or "(blank)") == name])
            for name in names
        ]
    stats: list[SegmentStats] = []
    for segment in applicable(export):
        for group, rows in groups:
            stats.append(_one(segment, group, rows, export, bad_lines, basis, holidays))
    return stats


def _one(
    segment: Segment,
    group: str | None,
    rows: Iterable[Row],
    export: Export,
    bad_lines: set[int],
    basis: str,
    holidays: frozenset[date],
) -> SegmentStats:
    # Which invoices a stretch applies to: open_age covers open invoices; a stretch that ends
    # at payment covers paid ones where a file may hold open invoices (the vendor profile).
    paid_only = segment.end == "paid_date" and "paid_date" not in export.profile.required
    values: list[int] = []
    no_date = 0
    excluded = 0
    for row in rows:
        if segment.name in ("intermediary_review", "intermediary_payment"):
            if row.get("funding_basis") != "reimbursement":
                continue
        paid = bool(row.get("paid_date"))
        if (segment.open_only and paid) or (paid_only and not paid):
            continue
        if row.line in bad_lines:
            excluded += 1
            continue
        if segment.start == CLOCK_START:
            started = texas.clock_start(row)
            start = started[0] if started else None
        else:
            start = parse_date(row.get(segment.start))
        if segment.end == EXPORT_DATE:
            end = export.export_date
        else:
            end = parse_date(row.get(segment.end))
        if start is None or end is None:
            no_date += 1
            continue
        values.append(days_between(start, end, basis, holidays))
    if not values:
        return SegmentStats(segment, group, basis, 0, no_date, excluded, None, None, None)
    within = sum(1 for value in values if value <= 30) / len(values)
    return SegmentStats(
        segment,
        group,
        basis,
        len(values),
        no_date,
        excluded,
        float(statistics.median(values)),
        percentile(values, 0.9),
        within,
    )
