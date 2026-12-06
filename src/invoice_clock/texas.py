"""texas: the statutory payment clock of Texas Government Code chapter 2251, as this tool reads it.

This is a reading of the statute for measurement, not legal advice:

- Section 2251.021(a): a payment is overdue on the 31st day after the latest of three events:
  the goods are received, the service is completed, the invoice is received. Section
  2251.021(b): the 46th day for a political subdivision whose governing body meets once a
  month or less often.
- Section 2251.025: interest accrues from the day the payment becomes overdue until it is
  mailed or electronically transmitted, at the rate in effect on September 1 of the fiscal year
  in which the payment became overdue: one percentage point above the prime rate published in
  The Wall Street Journal on the first weekday of July before.
- The tool computes simple interest on the invoice amount: amount × rate × days late / 365,
  rounded to the cent. Days late count from the last on-time day, so a payment on the overdue
  day is one day late.
"""

from __future__ import annotations

import csv
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

from invoice_clock.contract import Row, parse_date

#: The events that can start the clock, in the order the statute lists them.
START_FIELDS: tuple[str, ...] = ("goods_received_date", "service_completed_date", "received_date")
#: Overdue on the 31st day (§ 2251.021(a)) or, for a governing body that meets monthly or less
#: often, on the 46th day (§ 2251.021(b)).
OVERDUE_DAYS: tuple[int, ...] = (31, 46)
#: Days after invoice receipt within which § 2251.042(a) asks for notice of an error or dispute.
DISPUTE_NOTICE_DAYS = 21
CENT = Decimal("0.01")
RATE_COLUMNS = ("fiscal_year", "rate_percent", "source")

COMPTROLLER_FY2027 = "https://fmx.cpa.texas.gov/fmx/whatsnew/purchase/"
COMPTROLLER_FY2024 = "https://fmx.cpa.texas.gov/mt/fmx/whatsnew/audit/index.php"


@dataclass(frozen=True)
class Rate:
    """The late-payment interest rate for one state fiscal year (September 1 to August 31)."""

    fiscal_year: int
    percent: Decimal
    source: str


#: Rates the Texas Comptroller published for the state's prompt payment law, by fiscal year.
#: A fiscal year is named for the calendar year in which it ends. Add a year with --rates FILE.
RATES: dict[int, Rate] = {
    2024: Rate(2024, Decimal("9.25"), COMPTROLLER_FY2024),
    2025: Rate(2025, Decimal("9.50"), COMPTROLLER_FY2027),
    2026: Rate(2026, Decimal("8.50"), COMPTROLLER_FY2027),
    2027: Rate(2027, Decimal("7.75"), COMPTROLLER_FY2027),
}


@dataclass(frozen=True)
class Clock:
    """Where the statutory clock of one invoice starts and when it runs out."""

    start: date
    start_field: str
    last_on_time: date

    @property
    def overdue(self) -> date:
        return self.last_on_time + timedelta(days=1)


def fiscal_year(day: date) -> int:
    """The state fiscal year that contains a day: September 1 starts the next year."""
    return day.year + 1 if day.month >= 9 else day.year


def clock_start(row: Row) -> tuple[date, str] | None:
    """The latest of goods received, service completed and invoice received.

    None when the invoice receipt date is missing or unreadable: without it the clock has no
    defined start. When two events share the latest day, the one listed last wins.
    """
    if parse_date(row.get("received_date")) is None:
        return None
    latest: tuple[date, str] | None = None
    for name in START_FIELDS:
        day = parse_date(row.get(name))
        if day is not None and (latest is None or day >= latest[0]):
            latest = (day, name)
    return latest


def clock(row: Row, overdue_day: int = 31) -> Clock | None:
    """The statutory clock of a row, or None without a readable invoice receipt date."""
    if overdue_day not in OVERDUE_DAYS:
        raise ValueError("the overdue day is 31 or 46 (Government Code § 2251.021)")
    start = clock_start(row)
    if start is None:
        return None
    return Clock(start[0], start[1], start[0] + timedelta(days=overdue_day - 1))


def days_late(clock_: Clock, end: date) -> int:
    """Days after the last on-time day; zero when the payment came on time."""
    return max(0, (end - clock_.last_on_time).days)


def statutory_interest(amount: Decimal, percent: Decimal, days: int) -> Decimal:
    """Simple interest: amount × rate × days / 365, rounded half up to the cent."""
    if amount < 0 or percent < 0 or days < 0:
        raise ValueError("amount, rate and days must not be negative")
    raw = amount * percent / Decimal(100) * Decimal(days) / Decimal(365)
    return raw.quantize(CENT, rounding=ROUND_HALF_UP)


def rate_for(clock_: Clock, rates: Mapping[int, Rate]) -> Rate | None:
    """The rate of the fiscal year in which the payment became overdue, if one is on file."""
    return rates.get(fiscal_year(clock_.overdue))


def parse_money(text: str) -> Decimal | None:
    """A non-negative amount with a dot for decimals, such as 12.30; anything else is None."""
    text = text.strip()
    if not text or text.startswith(("+", "-")) or text.count(".") > 1:
        return None
    if not text.replace(".", "", 1).isdigit():
        return None
    try:
        return Decimal(text)
    except InvalidOperation:  # pragma: no cover - the checks above already guard this
        return None


def read_rates(path: Path | str) -> dict[int, Rate]:
    """Read fiscal_year, rate_percent, source; the rows replace or add to the built-in rates."""
    path = Path(path)
    lines = [
        line
        for line in path.read_text(encoding="utf-8-sig").splitlines()
        if line.strip() and not line.startswith("#")
    ]
    reader = csv.DictReader(lines, strict=True)
    missing = [column for column in RATE_COLUMNS if column not in (reader.fieldnames or [])]
    if missing:
        raise ValueError(f"{path.name}: the rates file needs the column(s) {', '.join(missing)}")
    rates = dict(RATES)
    try:
        for number, record in enumerate(reader, start=1):
            year_text = (record["fiscal_year"] or "").strip()
            percent = parse_money(record["rate_percent"] or "")
            source = (record["source"] or "").strip()
            if not (year_text.isdigit() and len(year_text) == 4) or percent is None or not source:
                raise ValueError(
                    f"{path.name}, rate {number}: needs a four-digit fiscal year, a rate in "
                    "percent such as 7.75 and a source"
                )
            rates[int(year_text)] = Rate(int(year_text), percent, source)
    except csv.Error as error:
        raise ValueError(f"{path.name}: the CSV cannot be read ({error})") from error
    return rates
