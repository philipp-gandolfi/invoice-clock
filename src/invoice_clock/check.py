"""check: test every row of an export against the contract, line by line."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation

from invoice_clock import texas
from invoice_clock.contract import (
    AMOUNT,
    CHAIN,
    CURRENCY,
    DATE_FIELDS,
    FUNDING_BASES,
    PASS_THROUGH,
    PASS_THROUGH_CHAIN,
    PASS_THROUGH_DATES,
    PAYEE_SIZES,
    TEXAS,
    TEXAS_DATES,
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
PASS_THROUGH_RULES: dict[str, tuple[str, str]] = {
    "IC-009": ("error", "The provider submitted before the service period ended"),
    "IC-010": ("error", "Funder payment predates the funding request"),
    "IC-011": ("error", "Funding dates need a funder ID"),
    "IC-012": ("error", "Reimbursement is out of order on a linked invoice"),
    "IC-013": ("error", "A provider advance follows settlement or conflicts with reimbursement"),
    "IC-014": ("info", "Provider submission is after its scheduled due date"),
    "IC-015": ("info", "Provider advance is after its scheduled due date"),
}
TEXAS_RULES: dict[str, tuple[str, str]] = {
    "IC-020": ("error", "The dispute notice predates the invoice receipt"),
    "IC-021": ("warning", "Payment predates the recorded goods receipt or service completion"),
    "IC-022": (
        "info",
        "No goods receipt or service completion is recorded; the clock starts at invoice receipt",
    ),
    "IC-023": ("info", "Paid after the statutory period"),
    "IC-024": ("info", "Open past the statutory period on the export date"),
    "IC-025": (
        "info",
        "A dispute notice is recorded; interest depends on how the dispute is resolved",
    ),
    "IC-026": ("info", "The dispute notice came more than 21 days after invoice receipt"),
    "IC-027": (
        "warning",
        "No interest rate is on file for the fiscal year in which the payment became overdue",
    ),
    "IC-028": ("info", "Recorded interest differs from the computed statutory interest"),
}
ALL_RULES = RULES | PASS_THROUGH_RULES | TEXAS_RULES
SEVERITIES: tuple[str, ...] = ("error", "warning", "info")
#: Scheduled due dates may lie in the future.
FUTURE_EXEMPT = frozenset({"due_date", "submission_due_date", "advance_due_date"})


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
        return ALL_RULES[self.rule][0]

    @property
    def title(self) -> str:
        return ALL_RULES[self.rule][1]

    def sort_key(self) -> tuple[int, int, str, str]:
        line = self.line if self.line is not None else 10**9
        return (SEVERITIES.index(self.severity), line, self.rule, self.field)


@dataclass
class CheckResult:
    """All findings for one export, and the rules that could not be applied."""

    export: Export
    findings: list[Finding]
    skipped: list[str] = field(default_factory=list)
    #: Lines whose anchor date lies outside the reporting window (IC-004).
    outside_window: set[int] = field(default_factory=set)
    #: The texas profile: overdue day (31 or 46) and the interest rates by fiscal year.
    overdue_day: int = 31
    rates: Mapping[int, texas.Rate] = field(default_factory=lambda: dict(texas.RATES))

    def count(self, severity: str) -> int:
        return sum(1 for finding in self.findings if finding.severity == severity)

    def by_rule(self) -> dict[str, int]:
        name = self.export.profile.name
        counts = {
            rule: 0
            for rule in ALL_RULES
            if (rule not in PASS_THROUGH_RULES or name == PASS_THROUGH)
            and (rule not in TEXAS_RULES or name == TEXAS)
        }
        for finding in self.findings:
            counts[finding.rule] += 1
        return counts

    def lines_with_errors(self) -> set[int]:
        return _error_lines(self.findings)

    def lines_outside_window(self) -> set[int]:
        """Lines without an error whose anchor date lies outside the reporting window."""
        return self.outside_window - self.lines_with_errors()

    def lines_left_out(self) -> set[int]:
        """Lines that measure leaves out: an error, or an anchor date outside the window."""
        return self.lines_with_errors() | self.outside_window

    @property
    def passed(self) -> bool:
        return self.count("error") == 0


def check(
    export: Export,
    *,
    misuse_threshold: float = 0.5,
    misuse_min_rows: int = 20,
    lookback_days: int = 730,
    overdue_day: int = 31,
    rates: Mapping[int, texas.Rate] | None = None,
) -> CheckResult:
    """Apply the export profile's rules to every row."""
    if overdue_day not in texas.OVERDUE_DAYS:
        raise ValueError("the overdue day is 31 or 46 (Government Code § 2251.021)")
    rates = dict(texas.RATES) if rates is None else dict(rates)
    if not 0 < misuse_threshold < 1:
        raise ValueError("the misuse threshold is a share between 0 and 1, such as 0.5")
    if misuse_min_rows < 1:
        raise ValueError("the misuse minimum must be at least one row")
    lines_by_id: dict[str, list[int]] = defaultdict(list)
    for row in export.rows:
        if row.get("record_id"):
            lines_by_id[row.get("record_id")].append(row.line)
    repeated = {record_id: lines for record_id, lines in lines_by_id.items() if len(lines) > 1}

    findings: list[Finding] = []
    outside: set[int] = set()
    for row in export.rows:
        findings.extend(_check_row(export, row, repeated, lookback_days))
        if export.profile.name == TEXAS:
            findings.extend(_check_texas(export, row, overdue_day, rates))
        if _outside_window(export, row):
            outside.add(row.line)
    findings.extend(
        _check_misuse(export, _error_lines(findings), misuse_threshold, misuse_min_rows)
    )
    findings.sort(key=Finding.sort_key)
    skipped = []
    if export.export_date is None:
        skipped.append("IC-003 (the file has no export date)")
    if export.window is None:
        skipped.append("IC-004 (the file has no reporting window)")
    return CheckResult(export, findings, skipped, outside, overdue_day, rates)


def _error_lines(findings: list[Finding]) -> set[int]:
    return {
        finding.line
        for finding in findings
        if finding.severity == "error" and finding.line is not None
    }


def _outside_window(export: Export, row: Row) -> bool:
    if export.window is None:
        return False
    anchor = parse_date(row.get(export.profile.anchor))
    return anchor is not None and not export.window[0] <= anchor <= export.window[1]


def _check_row(
    export: Export, row: Row, repeated: dict[str, list[int]], lookback_days: int
) -> list[Finding]:
    found: list[Finding] = []
    record_id = row.get("record_id")

    def add(rule: str, field: str, value: str, expected: str) -> None:
        found.append(Finding(rule, row.line, record_id, field, value, expected))

    profile = export.profile
    pass_through = profile.name == PASS_THROUGH
    date_fields = DATE_FIELDS
    if pass_through:
        date_fields = (*DATE_FIELDS, *PASS_THROUGH_DATES)
    elif profile.name == TEXAS:
        date_fields = (*DATE_FIELDS, *TEXAS_DATES)
    chain = PASS_THROUGH_CHAIN if pass_through else CHAIN
    if not any(value.strip() for value in row.values.values()):
        add("IC-001", "(row)", "all cells empty", "one invoice per row; delete empty rows")
        return found
    if row.cells != len(export.header):
        add(
            "IC-001", "(row)", f"{row.cells} cells", f"{len(export.header)} cells, as in the header"
        )

    for name in profile.required:
        if name in date_fields or name == "amount":
            continue
        if not row.get(name):
            add("IC-001", name, "", "a value")
    currency = row.get("currency")
    if currency and not CURRENCY.match(currency):
        add(
            "IC-001",
            "currency",
            currency,
            "three capital letters, as in ISO 4217 codes such as USD",
        )
    size = row.get("payee_size")
    if size and size not in PAYEE_SIZES:
        add("IC-001", "payee_size", size, "small, mwdbe or other")
    interest = row.get("interest_paid")
    if profile.name == TEXAS and interest and texas.parse_money(interest) is None:
        add(
            "IC-001",
            "interest_paid",
            interest,
            "an amount of zero or more, with a dot for decimals",
        )

    dates: dict[str, date] = {}
    for name in date_fields:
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
    for name in chain:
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
        for name, value in dates.items():
            if (start - value).days > lookback_days:
                add(
                    "IC-004",
                    name,
                    str(value),
                    f"at most {lookback_days} days before the window starts on {start}",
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

    if record_id in repeated:
        others = [str(line) for line in repeated[record_id] if line != row.line]
        where = f"line {others[0]}" if len(others) == 1 else f"lines {', '.join(others)}"
        add("IC-007", "record_id", record_id, f"unique; the same ID is also on {where}")

    if "paid_date" in dates and "due_date" in dates and dates["paid_date"] > dates["due_date"]:
        late = (dates["paid_date"] - dates["due_date"]).days
        add(
            "IC-008",
            "paid_date",
            f"{late} days after due_date {dates['due_date']}",
            "on or before due_date",
        )
    if pass_through:
        _check_pass_through(row, dates, add)
    return found


def _check_pass_through(
    row: Row, dates: dict[str, date], add: Callable[[str, str, str, str], None]
) -> None:
    def ordered(rule: str, start: str, end: str) -> None:
        if start in dates and end in dates and dates[end] < dates[start]:
            add(rule, end, str(dates[end]), f"on or after {start} {dates[start]}")

    ordered("IC-009", "service_period_end", "submitted_date")
    ordered("IC-010", "funder_invoice_date", "funder_paid_date")
    for name in ("funder_invoice_date", "funder_paid_date"):
        if name in dates and not row.get("funder_id"):
            add("IC-011", name, str(dates[name]), "funder_id for the linked cash request")

    basis = row.get("funding_basis")
    if basis and basis not in FUNDING_BASES:
        add("IC-001", "funding_basis", basis, "reimbursement, advance or blank")
    if basis == "reimbursement":
        ordered("IC-012", "submitted_date", "funder_invoice_date")
        ordered("IC-012", "funder_paid_date", "paid_date")
        if "advance_date" in dates:
            add("IC-013", "advance_date", str(dates["advance_date"]), "funding_basis of advance")
    ordered("IC-013", "advance_date", "paid_date")
    for rule, due, actual in (
        ("IC-014", "submission_due_date", "submitted_date"),
        ("IC-015", "advance_due_date", "advance_date"),
    ):
        if due in dates and actual in dates and dates[actual] > dates[due]:
            days_late = (dates[actual] - dates[due]).days
            add(rule, actual, f"{days_late} calendar days after {due} {dates[due]}", f"by {due}")


def _check_misuse(
    export: Export, error_lines: set[int], threshold: float, min_rows: int
) -> list[Finding]:
    """IC-005: a unit whose invoice_date equals received_date on most usable rows.

    Usable rows have no error and both dates. The share is a signal to confirm with the unit,
    not proof: same-day receipt can be legitimate.
    """
    flags: dict[str, list[bool]] = defaultdict(list)
    for row in export.rows:
        if row.line in error_lines:
            continue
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
                    f"{unit}: equals received_date on {same} of {len(equal)} usable rows "
                    f"({same / len(equal):.0%})",
                    f"at most {threshold:.0%} of a unit's usable rows; "
                    "confirm whether same-day receipt is expected",
                )
            )
    return found


def _days(count: int) -> str:
    return f"{count} day" if count == 1 else f"{count} days"


def _check_texas(
    export: Export, row: Row, overdue_day: int, rates: Mapping[int, texas.Rate]
) -> list[Finding]:
    """IC-020 to IC-028: the statutory clock of Government Code chapter 2251, as read here."""
    found: list[Finding] = []
    record_id = row.get("record_id")

    def add(rule: str, field: str, value: str, expected: str) -> None:
        found.append(Finding(rule, row.line, record_id, field, value, expected))

    received = parse_date(row.get("received_date"))
    paid = parse_date(row.get("paid_date"))
    notice = parse_date(row.get("dispute_notice_date"))
    deliveries = {
        name: day
        for name in ("goods_received_date", "service_completed_date")
        if (day := parse_date(row.get(name))) is not None
    }
    if notice is not None and received is not None and notice < received:
        add(
            "IC-020",
            "dispute_notice_date",
            f"{notice} is before received_date {received}",
            "on or after received_date",
        )
    if paid is not None:
        for name, day in deliveries.items():
            if paid < day:
                add(
                    "IC-021",
                    "paid_date",
                    f"{paid} is before {name} {day}",
                    "payment after delivery or completion, or a note on an advance payment",
                )
    if not deliveries:
        add(
            "IC-022",
            "goods_received_date",
            "",
            "goods_received_date or service_completed_date when either came after the invoice",
        )
    clock = texas.clock(row, overdue_day)
    if clock is None:
        return found  # IC-001 already reports the missing or unreadable receipt date
    if notice is not None:
        add(
            "IC-025",
            "dispute_notice_date",
            str(notice),
            "interest follows the resolution of the dispute (§ 2251.042)",
        )
        if received is not None and (notice - received).days > texas.DISPUTE_NOTICE_DAYS:
            add(
                "IC-026",
                "dispute_notice_date",
                f"{_days((notice - received).days)} after received_date {received}",
                f"within {texas.DISPUTE_NOTICE_DAYS} days (§ 2251.042(a))",
            )
    end = paid if paid is not None else export.export_date
    late = texas.days_late(clock, end) if end is not None else 0
    started = f"{clock.start_field} {clock.start} starts the clock"
    if late and notice is None:
        if paid is not None:
            add(
                "IC-023",
                "paid_date",
                f"{_days(late)} after the last on-time day {clock.last_on_time}; {started}",
                f"paid by {clock.last_on_time} (overdue on day {overdue_day}, § 2251.021)",
            )
        else:
            add(
                "IC-024",
                "paid_date",
                f"open {_days(late)} past the last on-time day {clock.last_on_time} on "
                f"{export.export_date}; {started}",
                f"paid by {clock.last_on_time} (overdue on day {overdue_day}, § 2251.021)",
            )
    rate = texas.rate_for(clock, rates)
    if late and notice is None and rate is None:
        year = texas.fiscal_year(clock.overdue)
        add(
            "IC-027",
            "paid_date",
            f"overdue on {clock.overdue}, fiscal year {year}",
            f"a rate for fiscal year {year}; add it with --rates FILE",
        )
    recorded = texas.parse_money(row.get("interest_paid"))
    if recorded is None or notice is not None or (late and rate is None):
        return found
    amount = texas.parse_money(row.get("amount"))
    if amount is None:
        return found  # IC-006 already reports the amount
    computed = texas.statutory_interest(amount, rate.percent, late) if late and rate else Decimal(0)
    if abs(recorded - computed) >= texas.CENT:
        basis = f"{_days(late)} at {rate.percent}%" if late and rate else "paid on time"
        add(
            "IC-028",
            "interest_paid",
            f"recorded {recorded}, computed {computed:.2f}",
            f"{computed:.2f}: {basis} on {amount}",
        )
    return found
