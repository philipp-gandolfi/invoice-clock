"""schedule: the wait a published payment calendar sets by itself.

A payer that pays in runs, such as a county that presents invoices to its commissioners court,
publishes a cutoff for each run and the day the run pays. An invoice received the day after one
cutoff waits for the next run. The calendar alone therefore fixes the shortest possible wait for
every day of the year, before any review starts. `invoice-clock calendar` reads such a calendar
and shows the receipt days whose earliest scheduled payment falls on or after the statutory
overdue day.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

from invoice_clock.contract import parse_date


@dataclass(frozen=True)
class Run:
    """One scheduled payment run: the last receipt day it takes and the day it pays."""

    line: int
    label: str
    cutoff: date
    payment: date


@dataclass(frozen=True)
class Gap:
    """The receipt days between two cutoffs, all paid by the later run at the earliest."""

    first_receipt: date
    run: Run
    longest_wait: int
    shortest_wait: int
    late_days: int
    last_late_receipt: date | None


@dataclass
class Calendar:
    """A calendar read from a file, and the gaps between its runs."""

    source: str
    cutoff_column: str
    payment_column: str
    overdue_day: int
    runs: list[Run]
    notes: list[str] = field(default_factory=list)

    @property
    def gaps(self) -> list[Gap]:
        found: list[Gap] = []
        for before, run in zip(self.runs, self.runs[1:], strict=False):
            first = before.cutoff + timedelta(days=1)
            # A receipt day d is late when the run pays on or after its overdue day.
            last_late = run.payment - timedelta(days=self.overdue_day)
            late_end = min(run.cutoff, last_late)
            late_days = max(0, (late_end - first).days + 1)
            found.append(
                Gap(
                    first_receipt=first,
                    run=run,
                    longest_wait=(run.payment - first).days,
                    shortest_wait=(run.payment - run.cutoff).days,
                    late_days=late_days,
                    last_late_receipt=late_end if late_days else None,
                )
            )
        return found


def read_calendar(
    path: Path | str,
    *,
    cutoff_column: str = "cutoff_date",
    payment_column: str = "payment_date",
    overdue_day: int = 31,
) -> Calendar:
    """Read a calendar: comment lines, a header, one run per row, in date order."""
    if overdue_day not in (31, 46):
        raise ValueError("the overdue day is 31 or 46 (Government Code § 2251.021)")
    path = Path(path)
    text = path.read_text(encoding="utf-8-sig")
    notes: list[str] = []
    body: list[str] = []
    first_data = 0
    for number, line in enumerate(text.splitlines(), start=1):
        if not body and (line.startswith("#") or not line.strip()):
            note = line.lstrip("#").strip()
            if note:
                notes.append(note)
            continue
        if not body:
            first_data = number
        body.append(line)
    if not body:
        raise ValueError(f"{path.name}: no header row")
    reader = csv.DictReader(io.StringIO("\n".join(body) + "\n"), strict=True)
    columns = reader.fieldnames or []
    missing = [name for name in (cutoff_column, payment_column) if name not in columns]
    if missing:
        raise ValueError(f"{path.name}: the calendar needs the column(s) {', '.join(missing)}")
    runs: list[Run] = []
    try:
        for record in reader:
            line_number = first_data + reader.line_num - 1
            if not any((value or "").strip() for value in record.values()):
                continue
            cutoff = parse_date(record[cutoff_column] or "")
            payment = parse_date(record[payment_column] or "")
            if cutoff is None or payment is None:
                raise ValueError(
                    f"{path.name}, line {line_number}: {cutoff_column} and {payment_column} "
                    "must be ISO dates (YYYY-MM-DD)"
                )
            if payment < cutoff:
                raise ValueError(
                    f"{path.name}, line {line_number}: {payment_column} {payment} is before "
                    f"{cutoff_column} {cutoff}"
                )
            if runs and cutoff <= runs[-1].cutoff:
                raise ValueError(
                    f"{path.name}, line {line_number}: the cutoffs must be in date order, "
                    "without repeats"
                )
            if runs and payment < runs[-1].payment:
                raise ValueError(
                    f"{path.name}, line {line_number}: the payment dates run backwards"
                )
            label = (record.get("label") or "").strip() or str(payment)
            runs.append(Run(line_number, label, cutoff, payment))
    except csv.Error as error:
        raise ValueError(f"{path.name}: the CSV cannot be read ({error})") from error
    if len(runs) < 2:
        raise ValueError(f"{path.name}: a calendar needs at least two runs")
    return Calendar(path.name, cutoff_column, payment_column, overdue_day, runs, notes)
