"""The open data contract: fields, profiles, the date chain and file metadata.

The human-readable contract is contract/invoice-clock.contract.yaml. The tests check
that this module and that file say the same thing.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

CONTRACT_VERSION = "0.2"
PASS_THROUGH = "pass_through"
TEXAS = "texas"

#: Every date the contract knows, in the order a payment moves through them.
DATE_FIELDS: tuple[str, ...] = (
    "service_date",
    "invoice_date",
    "received_date",
    "approved_date",
    "finance_received_date",
    "due_date",
    "paid_date",
)
#: Dates that must never run backwards. A missing optional date is skipped.
CHAIN: tuple[str, ...] = (
    "invoice_date",
    "received_date",
    "approved_date",
    "finance_received_date",
    "paid_date",
)
FIELDS: tuple[str, ...] = (
    "record_id",
    "payer_unit",
    "payee_id",
    "payee_size",
    "amount",
    "currency",
    *DATE_FIELDS,
    "contract_id",
    "funder_id",
    "funding_basis",
    "service_period_end",
    "submitted_date",
    "submission_due_date",
    "funder_invoice_date",
    "funder_paid_date",
    "advance_due_date",
    "advance_date",
    "goods_received_date",
    "service_completed_date",
    "dispute_notice_date",
    "interest_paid",
)
PASS_THROUGH_DATES = (
    "service_period_end",
    "submitted_date",
    "submission_due_date",
    "funder_invoice_date",
    "funder_paid_date",
    "advance_due_date",
    "advance_date",
)
PASS_THROUGH_CHAIN = ("invoice_date", "submitted_date", *CHAIN[1:])
#: Dates the texas profile adds: the two events that can start the statutory clock besides
#: invoice receipt, and the notice of an error or dispute (Gov't Code §§ 2251.021, 2251.042).
TEXAS_DATES = ("goods_received_date", "service_completed_date", "dispute_notice_date")
FUNDING_BASES = ("reimbursement", "advance")
PAYEE_SIZES: tuple[str, ...] = ("small", "mwdbe", "other")
META_KEYS: tuple[str, ...] = ("profile", "export_date", "window")
#: What each metadata key needs when it is written without a value.
META_NEEDS: dict[str, str] = {
    "profile": "needs payer, vendor, pass_through or texas",
    "export_date": "needs a date in YYYY-MM-DD format",
    "window": "needs two dates in YYYY-MM-DD format, written START..END",
}
META_LINE = re.compile(r"^([a-z_]+)\s*:\s*(.*)$")

ISO_DATE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
CURRENCY = re.compile(r"^[A-Z]{3}$")
AMOUNT = re.compile(r"^-?[0-9]+(\.[0-9]+)?$")


@dataclass(frozen=True)
class Profile:
    """What a file must contain, and which date anchors its reporting window."""

    name: str
    required: tuple[str, ...]
    anchor: str
    description: str


PROFILES: dict[str, Profile] = {
    "payer": Profile(
        name="payer",
        required=(
            "record_id",
            "payer_unit",
            "payee_id",
            "amount",
            "currency",
            "invoice_date",
            "received_date",
            "finance_received_date",
            "paid_date",
        ),
        anchor="paid_date",
        description="A payer's payment export: one row per paid invoice.",
    ),
    "vendor": Profile(
        name="vendor",
        required=("record_id", "payer_unit", "payee_id", "amount", "currency", "invoice_date"),
        anchor="invoice_date",
        description="A vendor's own list of invoices, paid and open.",
    ),
}
PROFILES[PASS_THROUGH] = Profile(
    name=PASS_THROUGH,
    required=(*PROFILES["vendor"].required, "contract_id"),
    anchor="invoice_date",
    description="An intermediary's invoice ledger or a funder's cash-request ledger.",
)
PROFILES[TEXAS] = Profile(
    name=TEXAS,
    required=(*PROFILES["vendor"].required, "received_date"),
    anchor="paid_date",
    description=(
        "A Texas payer's invoice ledger, paid and open, timed under Government Code chapter 2251."
    ),
)


class ContractError(ValueError):
    """The file cannot be read against the contract at all."""


@dataclass(frozen=True)
class Row:
    """One data row and the file line it came from."""

    line: int
    values: dict[str, str]
    cells: int

    def get(self, name: str) -> str:
        return self.values.get(name, "").strip()


@dataclass
class Export:
    """A file read against the contract."""

    source: str
    profile: Profile
    header: tuple[str, ...]
    rows: list[Row]
    export_date: date | None = None
    window: tuple[date, date] | None = None
    notes: list[str] = field(default_factory=list)


def parse_date(text: str) -> date | None:
    """Read an ISO calendar date (YYYY-MM-DD); anything else is None."""
    text = text.strip()
    if not ISO_DATE.match(text):
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def parse_window(text: str) -> tuple[date, date]:
    """Read a reporting window written as START..END."""
    parts = [part.strip() for part in text.split("..")]
    if len(parts) != 2:
        raise ContractError(f"window must be START..END, got {text!r}")
    start, end = parse_date(parts[0]), parse_date(parts[1])
    if start is None or end is None or end < start:
        raise ContractError(f"window must be two ISO dates in order, got {text!r}")
    return start, end


def read_export(
    path: Path | str,
    *,
    profile: str | None = None,
    export_date: date | None = None,
    window: tuple[date, date] | None = None,
) -> Export:
    """Read a CSV file (UTF-8, comma-separated) against the contract."""
    path = Path(path)
    try:
        raw = path.read_bytes()
    except OSError as error:
        raise ContractError(f"{path}: {error.strerror or error}") from error
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ContractError(
            f"{path.name}: the file is not UTF-8; save it as CSV UTF-8 and try again"
        ) from error
    return parse_export(
        text, source=path.name, profile=profile, export_date=export_date, window=window
    )


def parse_export(
    text: str,
    *,
    source: str = "<text>",
    profile: str | None = None,
    export_date: date | None = None,
    window: tuple[date, date] | None = None,
) -> Export:
    """Parse CSV text: leading '# key: value' lines, one header row, data rows.

    Only line feeds and carriage returns end a line, as in CSV; quoted cells may span lines.
    Every row keeps the number of the file line it starts on. The CSV is read strictly: a
    quotation mark that is never closed stops the run instead of swallowing the rows after it.
    """
    stream = io.StringIO(text.removeprefix("\ufeff"), newline="")
    meta: dict[str, str] = {}
    notes: list[str] = []
    consumed = 0
    while True:
        position = stream.tell()
        line = stream.readline()
        if not line:
            raise ContractError(f"{source}: no header row")
        body = line.rstrip("\r\n")
        if body.startswith("#") or not body.strip():
            consumed += 1
            content = body.lstrip("#").strip()
            match = META_LINE.match(content)
            if match and match.group(1) in META_KEYS:
                key, value = match.group(1), match.group(2).strip()
                if not value:
                    raise ContractError(f"{source}, line {consumed}: {key} {META_NEEDS[key]}")
                meta[key] = value
            elif content:
                notes.append(content)
            continue
        stream.seek(position)
        break

    reader = csv.reader(stream, strict=True)

    def next_record(first_line: int) -> list[str]:
        try:
            return next(reader)
        except csv.Error as error:
            raise ContractError(
                f"{source}: the record that starts on line {first_line} cannot be read as CSV "
                f"({error}); a quotation mark is probably not closed"
            ) from error

    header = tuple(cell.strip() for cell in next_record(consumed + 1))
    if len(header) == 1 and ";" in header[0]:
        raise ContractError(f"{source}: the header uses semicolons; the contract expects commas")
    duplicates = sorted({column for column in header if header.count(column) > 1})
    if duplicates:
        raise ContractError(f"{source}: duplicate column(s) {', '.join(duplicates)}")
    name = profile or meta.get("profile", "payer")
    if name not in PROFILES:
        raise ContractError(f"{source}: unknown profile {name!r}; use one of {', '.join(PROFILES)}")
    chosen = PROFILES[name]
    missing = [column for column in chosen.required if column not in header]
    if missing:
        raise ContractError(
            f"{source}: the {chosen.name} profile needs the column(s) {', '.join(missing)}"
        )

    if export_date is None and "export_date" in meta:
        export_date = parse_date(meta["export_date"])
        if export_date is None:
            raise ContractError(f"{source}: export_date must be an ISO date")
    if window is None and "window" in meta:
        window = parse_window(meta["window"])
    if window is not None and window[1] < window[0]:
        raise ContractError(f"{source}: the window ends before it starts")

    rows: list[Row] = []
    while True:
        first_line = consumed + reader.line_num + 1
        try:
            cells = next_record(first_line)
        except StopIteration:
            break
        if not cells or (len(cells) == 1 and not cells[0].strip()):
            continue  # a blank line; a row of empty cells is kept and checked
        padded = cells + [""] * (len(header) - len(cells))
        rows.append(Row(first_line, dict(zip(header, padded, strict=False)), len(cells)))

    unknown = [column for column in header if column not in FIELDS]
    if unknown:
        notes.append(f"columns outside the contract are ignored: {', '.join(unknown)}")
    return Export(source, chosen, header, rows, export_date, window, notes)
