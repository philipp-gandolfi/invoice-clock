"""check: test every row of an export against the contract, line by line."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from invoice_clock.contract import (
    AMOUNT,
    CHAIN,
    CURRENCY,
    DATE_FIELDS,
    PAYEE_SIZES,
    Export,
    Row,
    parse_date,
)

#: Rule ID -> (severity, what it means). The order of severities is error, warning, info.
RULES: dict[str, tuple[str, str]] = {
    "IC-001": ("error", "A required value is missing, or a value cannot be read"),
    "IC-002": ("error", "Dates run backwards, or the due date lies before the invoice date"),
    "IC-003": ("error", "A date other than the due date lies after the export date"),
    "IC-004": (
        "warning",
        "The anchor date lies outside the reporting window, or a date lies more than 730 days "
        "before it",
    ),
    "IC-005": ("warning", "One unit has the invoice date equal to the receipt date on most rows"),
    "IC-006": ("error", "The amount is missing, unreadable, zero or negative"),
    "IC-007": ("error", "A record ID appears more than once"),
    "IC-008": ("info", "Paid after the due date"),
}
SEVERITIES: tuple[str, ...] = ("error", "warning", "info")
#: A due date may lie in the future; every other date may not.
FUTURE_EXEMPT: frozenset[str] = frozenset({"due_date"})


@dataclass(frozen=True)
class Finding:
    """One broken rule: where, what was found, and what the contract expects."""

    rule: str
    line: int | None
    record_id: str
    field: str
    value: str
    expected: str

    @property
    def severity(self) -> str:
        return RULES[self.rule][0]

    @property
    def title(self) -> str:
        return RULES[self.rule][1]

    def sort_key(self) -> tuple[int, int, str, str]:
        line = self.line if self.line is not None else 10**9
        return (SEVERITIES.index(self.severity), line, self.rule, self.field)


@dataclass
class CheckResult:
    """All findings for one export, and the rules that could not be applied."""

    export: Export
    findings: list[Finding]
    skipped: list[str] = field(default_factory=list)

    def count(self, severity: str) -> int:
        return sum(1 for finding in self.findings if finding.severity == severity)

    def by_rule(self) -> dict[str, int]:
        counts: dict[str, int] = {rule: 0 for rule in RULES}
        for finding in self.findings:
            counts[finding.rule] += 1
        return counts

    def lines_with_errors(self) -> set[int]:
        return {
            finding.line
            for finding in self.findings
            if finding.severity == "error" and finding.line is not None
        }

    @property
    def passed(self) -> bool:
        return self.count("error") == 0


def check(
    export: Export,
    *,
    misuse_threshold: float = 0.5,
    misuse_min_rows: int = 20,
    lookback_days: int = 730,
) -> CheckResult:
    """Apply rules IC-001 to IC-008 to every row of the export."""
    if not 0 < misuse_threshold < 1:
        raise ValueError("the misuse threshold is a share between 0 and 1, such as 0.5")
    if misuse_min_rows < 1:
        raise ValueError("the misuse minimum must be at least one row")
    findings: list[Finding] = []
    first_seen: dict[str, int] = {}
    for row in export.rows:
        findings.extend(_check_row(export, row, first_seen, lookback_days))
    findings.extend(_check_misuse(export, misuse_threshold, misuse_min_rows))
    findings.sort(key=Finding.sort_key)
    skipped = []
    if export.export_date is None:
        skipped.append("IC-003 (the file has no export date)")
    if export.window is None:
        skipped.append("IC-004 (the file has no reporting window)")
    return CheckResult(export, findings, skipped)


def _check_row(
    export: Export, row: Row, first_seen: dict[str, int], lookback_days: int
) -> list[Finding]:
    found: list[Finding] = []
    record_id = row.get("record_id")

    def add(rule: str, field: str, value: str, expected: str) -> None:
        found.append(Finding(rule, row.line, record_id, field, value, expected))

    profile = export.profile
    if row.cells != len(export.header):
        add(
            "IC-001", "(row)", f"{row.cells} cells", f"{len(export.header)} cells, as in the header"
        )

    for name in profile.required:
        if name in DATE_FIELDS or name == "amount":
            continue
        if not row.get(name):
            add("IC-001", name, "", "a value")
    currency = row.get("currency")
    if currency and not CURRENCY.match(currency):
        add("IC-001", "currency", currency, "a three-letter ISO 4217 code such as USD")
    size = row.get("payee_size")
    if size and size not in PAYEE_SIZES:
        add("IC-001", "payee_size", size, "small, mwdbe or other")

    dates: dict[str, date] = {}
    for name in DATE_FIELDS:
        raw = row.get(name)
        if not raw:
            if name in profile.required:
                add("IC-001", name, "", "an ISO date (YYYY-MM-DD)")
            continue
        parsed = parse_date(raw)
        if parsed is None:
            add("IC-001", name, raw, "an ISO date (YYYY-MM-DD)")
            continue
        dates[name] = parsed

    previous: str | None = None
    for name in CHAIN:
        if name not in dates:
            continue
        if previous is not None and dates[name] < dates[previous]:
            add(
                "IC-002",
                name,
                f"{dates[name]} is before {previous} {dates[previous]}",
                f"{name} on or after {previous}",
            )
        previous = name
    if (
        "due_date" in dates
        and "invoice_date" in dates
        and dates["due_date"] < dates["invoice_date"]
    ):
        add(
            "IC-002",
            "due_date",
            f"{dates['due_date']} is before invoice_date {dates['invoice_date']}",
            "due_date on or after invoice_date",
        )

    if export.export_date is not None:
        for name, value in dates.items():
            if name not in FUTURE_EXEMPT and value > export.export_date:
                add(
                    "IC-003", name, str(value), f"on or before the export date {export.export_date}"
                )

    if export.window is not None:
        start, end = export.window
        anchor = dates.get(profile.anchor)
        if anchor is not None and not start <= anchor <= end:
            add(
                "IC-004",
                profile.anchor,
                str(anchor),
                f"within the reporting window {start} to {end}",
            )
        floor = start - timedelta(days=lookback_days)
        for name, value in dates.items():
            if value < floor:
                add(
                    "IC-004",
                    name,
                    str(value),
                    f"not before {floor} ({lookback_days} days before the window)",
                )

    raw_amount = row.get("amount")
    amount: Decimal | None = None
    if AMOUNT.match(raw_amount):
        try:
            amount = Decimal(raw_amount)
        except InvalidOperation:  # pragma: no cover - the pattern already guards this
            amount = None
    if amount is None or amount <= 0:
        add("IC-006", "amount", raw_amount, "a number greater than zero, with a dot for decimals")

    if record_id:
        if record_id in first_seen:
            add(
                "IC-007",
                "record_id",
                record_id,
                f"unique; first seen on line {first_seen[record_id]}",
            )
        else:
            first_seen[record_id] = row.line

    if "paid_date" in dates and "due_date" in dates and dates["paid_date"] > dates["due_date"]:
        late = (dates["paid_date"] - dates["due_date"]).days
        add(
            "IC-008",
            "paid_date",
            f"{late} days after due_date {dates['due_date']}",
            "on or before due_date",
        )
    return found


def _check_misuse(export: Export, threshold: float, min_rows: int) -> list[Finding]:
    """IC-005: a unit whose invoice_date equals received_date on most rows."""
    flags: dict[str, list[bool]] = defaultdict(list)
    for row in export.rows:
        invoice, received = (
            parse_date(row.get("invoice_date")),
            parse_date(row.get("received_date")),
        )
        if invoice is not None and received is not None:
            flags[row.get("payer_unit")].append(invoice == received)
    found: list[Finding] = []
    for unit, equal in sorted(flags.items()):
        same = sum(equal)
        if len(equal) >= min_rows and same / len(equal) > threshold:
            found.append(
                Finding(
                    "IC-005",
                    None,
                    "",
                    "invoice_date",
                    f"{unit}: equals received_date on {same} of {len(equal)} rows "
                    f"({same / len(equal):.0%})",
                    f"at most {threshold:.0%} of a unit's rows",
                )
            )
    return found
