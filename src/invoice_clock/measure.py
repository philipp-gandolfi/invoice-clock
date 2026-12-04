"""measure: days for each stretch of the invoice clock, each number labeled."""

from __future__ import annotations

import math
import statistics
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from invoice_clock.check import CheckResult
from invoice_clock.contract import Export, Row, parse_date

EXPORT_DATE = "export_date"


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
        ("payer",),
    ),
    Segment(
        "review",
        "received_date",
        "approved_date",
        "received to approved, where approved_date exists",
        ("payer",),
    ),
    Segment(
        "handoff",
        "approved_date",
        "finance_received_date",
        "approved to receipt in finance, where approved_date exists",
        ("payer",),
    ),
    Segment(
        "finance", "finance_received_date", "paid_date", "receipt in finance to payment", ("payer",)
    ),
    Segment(
        "department",
        "received_date",
        "finance_received_date",
        "complete invoice received to receipt in finance",
        ("payer",),
    ),
    Segment(
        "total", "received_date", "paid_date", "complete invoice received to payment", ("payer",)
    ),
    Segment(
        "vendor_wait",
        "invoice_date",
        "paid_date",
        "the vendor's wait: invoice date to payment",
        ("payer", "vendor"),
    ),
    Segment(
        "open_age",
        "invoice_date",
        EXPORT_DATE,
        "open invoices: invoice date to export date",
        ("vendor",),
        open_only=True,
    ),
)


@dataclass(frozen=True)
class SegmentStats:
    """The numbers for one stretch, and what they measure."""

    segment: Segment
    group: str | None
    basis: str
    n: int
    excluded: int
    median: float | None
    p90: int | None
    within_30: float | None

    @property
    def label(self) -> str:
        return (
            f"{self.segment.name}: {self.segment.start} -> {self.segment.end}, "
            f"{self.basis} days, n={self.n}, left out={self.excluded}"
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
    bad_lines = result.lines_with_errors()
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
    optional = [
        name
        for name in (segment.start, segment.end)
        if name != EXPORT_DATE and name not in export.profile.required
    ]
    values: list[int] = []
    excluded = 0
    for row in rows:
        if segment.open_only:
            if row.get("paid_date"):
                continue
        elif any(not row.get(name) for name in optional):
            continue
        start = parse_date(row.get(segment.start))
        if segment.end == EXPORT_DATE:
            end = export.export_date
        else:
            end = parse_date(row.get(segment.end))
        if row.line in bad_lines or start is None or end is None:
            excluded += 1
            continue
        values.append(days_between(start, end, basis, holidays))
    if not values:
        return SegmentStats(segment, group, basis, 0, excluded, None, None, None)
    within = sum(1 for value in values if value <= 30) / len(values)
    return SegmentStats(
        segment,
        group,
        basis,
        len(values),
        excluded,
        float(statistics.median(values)),
        percentile(values, 0.9),
        within,
    )
