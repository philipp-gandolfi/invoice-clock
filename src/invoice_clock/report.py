"""Render results as terminal text, Markdown and JSON."""

from __future__ import annotations

import csv
import io
from decimal import Decimal
from typing import Any

from invoice_clock.check import ALL_RULES, SEVERITIES, CheckResult, Finding
from invoice_clock.interest import InterestLine, InterestResult
from invoice_clock.measure import SegmentStats
from invoice_clock.price import Offer, OfferCost, WaitCost
from invoice_clock.schedule import Calendar

NOTICE_LIMIT = 10


def number(value: int) -> str:
    return f"{value:,}"


def days(value: float | None) -> str:
    if value is None:
        return "–"
    return f"{value:.0f}" if value == int(value) else f"{value:.1f}"


def share(value: float | None) -> str:
    """A share as a whole percent; never rounds a gap away (99.6% shows as >99%)."""
    if value is None:
        return "–"
    if 0.99 < value < 1:
        return ">99%"
    if 0 < value < 0.01:
        return "<1%"
    return f"{value:.0%}"


def within_heading(basis: str) -> str:
    return "within 30 days" if basis == "calendar" else "within 30 business days"


def percent(value: float, digits: int = 1) -> str:
    return f"{value * 100:.{digits}f}%"


def _cell(text: str) -> str:
    return text.replace("|", "\\|")


def _header(result: CheckResult) -> list[str]:
    export = result.export
    parts = [f"File: `{export.source}`", f"Profile: {export.profile.name}"]
    if export.export_date:
        parts.append(f"Export date: {export.export_date}")
    if export.window:
        parts.append(f"Window: {export.window[0]} to {export.window[1]}")
    parts.append(f"Rows: {number(len(export.rows))}")
    lines = [" · ".join(parts)]
    lines += [f"> {note}" for note in export.notes]
    return lines


def _outside_phrase(result: CheckResult) -> str | None:
    outside = len(result.lines_outside_window())
    if not outside:
        return None
    return (
        f"{number(outside)} rows without an error have {result.export.profile.anchor} "
        "outside the reporting window"
    )


def counted(value: int, word: str) -> str:
    """'1 warning', '2 warnings', '1,204 rows'."""
    return f"{number(value)} {word}" if value == 1 else f"{number(value)} {word}s"


def verdict(result: CheckResult) -> str:
    bad = len(result.lines_with_errors())
    measured = len(result.export.rows) - len(result.lines_left_out())
    rest = (
        f"{counted(result.count('warning'), 'warning')}, {counted(result.count('info'), 'notice')}"
    )
    tail = f"{counted(measured, 'row')} count in measure"
    if _outside_phrase(result):
        tail += f"; {_outside_phrase(result)} and are left out"
    if result.passed:
        return f"PASS: no errors, {rest}. {tail}."
    return (
        f"FAIL: {counted(result.count('error'), 'error')} on {counted(bad, 'row')}, {rest}. {tail}."
    )


def excluded_line(result: CheckResult) -> str:
    parts = []
    if not result.passed:
        parts.append(f"{number(len(result.lines_with_errors()))} rows with an error in check")
    outside = len(result.lines_outside_window())
    if outside:
        parts.append(
            f"{number(outside)} rows with {result.export.profile.anchor} outside the reporting "
            "window"
        )
    if not parts:
        return "Left out: none."
    return "Left out: " + "; ".join(parts) + "."


def skipped_line(result: CheckResult) -> str | None:
    if not result.skipped:
        return None
    return "Not applied: " + "; ".join(result.skipped) + "."


def check_text(result: CheckResult, limit: int = 15) -> str:
    export = result.export
    lines = [
        f"invoice-clock check: {export.source} ({export.profile.name} profile, "
        f"{number(len(export.rows))} rows)",
        verdict(result),
    ]
    if skipped_line(result):
        lines.append(str(skipped_line(result)))
    shown = [finding for finding in result.findings if finding.severity != "info"]
    for finding in shown[:limit]:
        where = f"line {finding.line}" if finding.line is not None else "file"
        lines.append(
            f"  {where:<10} {finding.record_id:<14} {finding.rule} {finding.severity:<7} "
            f"{finding.field}: {finding.value or '(empty)'}"
        )
    if len(shown) > limit:
        lines.append(
            f"  (first {limit} of {len(shown)} errors and warnings; --report FILE writes all)"
        )
    return "\n".join(lines)


def check_markdown(result: CheckResult) -> str:
    lines = ["# invoice-clock check", ""]
    lines += _header(result)
    lines += ["", f"**{verdict(result)}**", ""]
    if skipped_line(result):
        lines += [str(skipped_line(result)), ""]
    lines += ["## Rules", ""]
    lines += ["| Rule | Severity | Meaning | Findings |", "|---|---|---|---:|"]
    for rule, count in result.by_rule().items():
        severity, meaning = ALL_RULES[rule]
        lines.append(f"| {rule} | {severity} | {meaning} | {number(count)} |")
    serious = [finding for finding in result.findings if finding.severity != "info"]
    notices = [finding for finding in result.findings if finding.severity == "info"]
    lines += ["", "## Errors and warnings", ""]
    if serious:
        lines += _table(serious)
    else:
        lines.append("None.")
    if notices:
        title = "## Notices"
        if len(notices) > NOTICE_LIMIT:
            title += f" (first {NOTICE_LIMIT} of {number(len(notices))})"
        lines += ["", title, ""]
        lines += _table(notices[:NOTICE_LIMIT])
    return "\n".join(lines) + "\n"


def _table(findings: list[Finding]) -> list[str]:
    lines = [
        "| Line | Record | Rule | Severity | Field | Found | Expected |",
        "|---:|---|---|---|---|---|---|",
    ]
    for finding in findings:
        line = str(finding.line) if finding.line is not None else "file"
        lines.append(
            f"| {line} | {_cell(finding.record_id)} | {finding.rule} | {finding.severity} | "
            f"{finding.field} | {_cell(finding.value) or '(empty)'} | {_cell(finding.expected)} |"
        )
    return lines


def check_json(result: CheckResult) -> dict[str, Any]:
    export = result.export
    return {
        "file": export.source,
        "notes": export.notes,
        "profile": export.profile.name,
        "export_date": str(export.export_date) if export.export_date else None,
        "window": [str(day) for day in export.window] if export.window else None,
        "rows": len(export.rows),
        "passed": result.passed,
        "counts": {severity: result.count(severity) for severity in SEVERITIES},
        "rows_with_errors": len(result.lines_with_errors()),
        "rows_outside_window": len(result.lines_outside_window()),
        "not_applied": result.skipped,
        "findings": [
            {
                "rule": finding.rule,
                "severity": finding.severity,
                "line": finding.line,
                "record_id": finding.record_id,
                "field": finding.field,
                "found": finding.value,
                "expected": finding.expected,
            }
            for finding in result.findings
        ],
    }


MEASURE_NOTE = (
    "Each number measures one stretch of the clock. A short stretch in finance and a long wait "
    "for the vendor can both be true in the same export, so read every number with its stretch."
)
PASS_THROUGH_NOTE = (
    "Each number measures the named interval and its stated population. "
    "Reimbursement-specific stretches cover explicitly linked reimbursement rows. "
    "Some intervals overlap. Signed lateness is negative for an event before its deadline."
)
TEXAS_NOTE = (
    "statutory runs from the latest of goods received, service completed and invoice "
    "received to payment; its share within 30 days is the share paid by the last on-time day "
    "when a payment is overdue on day 31 (Government Code § 2251.021(a)). The other stretches "
    "read as in the payer profile, and some overlap."
)
COLUMNS_NOTE = (
    "n counts the rows measured, no date the rows without an error that lack a date the "
    "stretch needs, and left out the rows set aside above. Medians, percentiles and the "
    "30-day share cover the measured rows only."
)


def _open_note(result: CheckResult) -> str | None:
    export = result.export
    if export.profile.name in ("vendor", "pass_through", "texas") and export.export_date is None:
        return "open_age: the file has no export date, so open invoices are not aged."
    return None


def measure_text(stats: list[SegmentStats], result: CheckResult, basis: str) -> str:
    export = result.export
    lines = [
        f"invoice-clock measure: {export.source} ({export.profile.name} profile, {basis} days)",
        excluded_line(result),
    ]
    groups = sorted({item.group for item in stats if item.group is not None})
    width = len(within_heading(basis))
    for group in [None, *groups]:
        if group is not None:
            lines += ["", f"{group}:"]
        lines.append(
            f"{'stretch':<12} {'from -> to':<44} {'n':>6} {'no date':>8} {'left out':>9} "
            f"{'median':>7} {'p90':>5} {within_heading(basis):>{width}}"
        )
        for item in stats:
            if item.group != group:
                continue
            span = f"{item.segment.start} -> {item.segment.end}"
            lines.append(
                f"{item.segment.name:<12} {span:<44} {number(item.n):>6} "
                f"{number(item.no_date):>8} {number(item.excluded):>9} {days(item.median):>7} "
                f"{days(item.p90):>5} {share(item.within_30):>{width}}"
            )
    if _open_note(result):
        lines.append(str(_open_note(result)))
    lines.append(_measure_note(export.profile.name))
    return "\n".join(lines)


def _measure_note(profile: str) -> str:
    if profile == "pass_through":
        return PASS_THROUGH_NOTE
    if profile == "texas":
        return TEXAS_NOTE
    return MEASURE_NOTE


def measure_markdown(stats: list[SegmentStats], result: CheckResult, basis: str) -> str:
    lines = ["# invoice-clock measure", ""]
    lines += _header(result)
    lines += [
        "",
        f"Unit: {basis} days. {excluded_line(result).replace(' check', ' `check`')}",
        "",
        COLUMNS_NOTE,
        "",
    ]
    groups = sorted({item.group for item in stats if item.group is not None})
    for group in [None, *groups]:
        if group is not None:
            lines += ["", f"## {group}", ""]
        lines += [
            "| Stretch | Measures | From → to | n | No date | Left out | Median | "
            f"90th percentile | {within_heading(basis).capitalize()} |",
            "|---|---|---|---:|---:|---:|---:|---:|---:|",
        ]
        for item in stats:
            if item.group != group:
                continue
            lines.append(
                f"| {item.segment.name} | {item.segment.meaning} | {item.segment.start} → "
                f"{item.segment.end} | {number(item.n)} | {number(item.no_date)} | "
                f"{number(item.excluded)} | {days(item.median)} | {days(item.p90)} | "
                f"{share(item.within_30)} |"
            )
    if _open_note(result):
        lines += ["", str(_open_note(result))]
    lines += ["", _measure_note(result.export.profile.name)]
    return "\n".join(lines) + "\n"


def measure_json(stats: list[SegmentStats], result: CheckResult) -> dict[str, Any]:
    export = result.export
    return {
        "file": export.source,
        "notes": export.notes,
        "profile": export.profile.name,
        "window": [str(day) for day in export.window] if export.window else None,
        "left_out_rows": {
            "with_errors": len(result.lines_with_errors()),
            "outside_window": len(result.lines_outside_window()),
        },
        "stretches": [
            {
                "stretch": item.segment.name,
                "from": item.segment.start,
                "to": item.segment.end,
                "group": item.group,
                "basis": item.basis,
                "n": item.n,
                "no_date": item.no_date,
                "left_out": item.excluded,
                "median": item.median,
                "p90": item.p90,
                "within_30": item.within_30,
                "within_30_counts": f"{item.basis} days",
                "label": item.label,
            }
            for item in stats
        ],
    }


def offer_text(cost: OfferCost, title: str, reference: float | None = None) -> str:
    lines = [
        f"{title}: {cost.fee * 100:g}% fee for being paid {cost.days_earlier:g} days earlier",
        f"Effective yearly cost: {percent(cost.simple)} simple, "
        f"{percent(cost.compound)} compounded",
    ]
    if reference:
        lines.append(f"Reference rate for comparison: {percent(reference, 2)} a year")
    return "\n".join(lines)


def wait_text(cost: WaitCost) -> str:
    return (
        f"Waiting {cost.days:g} days on {cost.amount:,.2f} at {percent(cost.annual_rate, 2)} "
        f"a year costs {cost.simple:,.2f} simple or {cost.compound:,.2f} compounded"
    )


def offers_markdown(
    offers: list[Offer],
    source: str,
    reference: float | None = None,
    notes: list[str] | None = None,
) -> str:
    lines = ["# invoice-clock price", "", f"File: `{source}` · Offers: {len(offers)}"]
    lines += [f"> {note}" for note in notes or []]
    lines += [
        "",
        "| Offer | Description | Fee | Standard days | Paid after | Days earlier | "
        "Yearly cost, simple | Yearly cost, compounded |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for offer in offers:
        cost = offer.cost
        lines.append(
            f"| {offer.offer_id} | {_cell(offer.description)} | {cost.fee * 100:g}% | "
            f"{offer.standard_days} | {offer.paid_after_days} | {cost.days_earlier:g} | "
            f"{percent(cost.simple)} | {percent(cost.compound)} |"
        )
    if reference:
        lines += ["", f"Reference rate for comparison: {percent(reference, 2)} a year."]
    lines += [
        "",
        "Formulas: simple = fee / (1 - fee) × 365 / days earlier; "
        "compounded = (1 / (1 - fee)) ^ (365 / days earlier) - 1.",
    ]
    return "\n".join(lines) + "\n"


def offers_text(offers: list[Offer]) -> str:
    lines = [
        f"{'offer':<6} {'fee':>5} {'days earlier':>13} {'simple':>8} {'compounded':>11}  "
        "description"
    ]
    for offer in offers:
        cost = offer.cost
        lines.append(
            f"{offer.offer_id:<6} {cost.fee * 100:>4g}% {cost.days_earlier:>13g} "
            f"{percent(cost.simple):>8} {percent(cost.compound):>11}  {offer.description}"
        )
    return "\n".join(lines)


def money(value: Decimal) -> str:
    return f"{value:,.2f}"


def texas_reading(overdue_day: int) -> str:
    section = "§ 2251.021(a)" if overdue_day == 31 else "§ 2251.021(b)"
    return (
        "Reading of Texas Government Code chapter 2251, not legal advice: a payment is overdue "
        f"on day {overdue_day} after the latest of goods received, service completed and invoice "
        f"received ({section}). Interest is simple, at the rate for the state fiscal year in "
        "which the payment became overdue (§ 2251.025): amount × rate × days late / 365, "
        "rounded to the cent. Days late count from the last on-time day."
    )


def _sums(priced: InterestResult, lines: list[InterestLine]) -> tuple[str, str]:
    totals = priced.totals(lines)
    if not totals:
        return "–", "–"
    amounts = "; ".join(f"{money(pair[0])} {currency}" for currency, pair in totals.items())
    interest = "; ".join(f"{money(pair[1])} {currency}" for currency, pair in totals.items())
    return amounts, interest


def _interest_groups(priced: InterestResult) -> list[tuple[str, int, str, str]]:
    as_of = str(priced.as_of) if priced.as_of else "the export date"
    paid_amount, paid_interest = _sums(priced, priced.paid_late)
    open_amount, open_interest = _sums(priced, priced.open_late)
    groups = [
        ("Paid after the statutory period", len(priced.paid_late), paid_amount, paid_interest),
        (
            f"Open past the statutory period on {as_of}, interest accrued to that day",
            len(priced.open_late),
            open_amount,
            open_interest,
        ),
        ("Paid on time", priced.on_time, "", ""),
        (f"Open within the statutory period on {as_of}", priced.open_within, "", ""),
        ("Dispute notice recorded: interest not computed (§ 2251.042)", priced.disputed, "", ""),
        ("Left out: an error in check, or paid outside the window", priced.left_out, "", ""),
    ]
    if priced.open_unaged:
        groups.append(("Open, not aged: no export date or --as-of", priced.open_unaged, "", ""))
    return groups


def interest_text(priced: InterestResult, limit: int = 10) -> str:
    export = priced.check.export
    lines = [
        f"invoice-clock price --interest: {export.source} (texas profile, "
        f"{number(len(export.rows))} rows, overdue on day {priced.check.overdue_day})"
    ]
    for label, count, amount, interest in _interest_groups(priced):
        tail = f": {amount} invoiced, {interest} statutory interest" if amount else ""
        lines.append(f"  {label}: {number(count)}{tail}")
    for rate, count in priced.rates_used():
        lines.append(f"  Fiscal year {rate.fiscal_year}: {rate.percent}% on {count} invoices")
    if priced.without_rate:
        lines.append(f"  No rate on file for {number(priced.without_rate)} late invoices (IC-027)")
    for item in priced.lines[:limit]:
        interest = money(item.interest) if item.interest is not None else "no rate"
        lines.append(
            f"  line {item.line:<6} {item.record_id:<14} {item.days_late:>4} days late  "
            f"{money(item.amount):>14} {item.currency}  interest {interest}"
        )
    if len(priced.lines) > limit:
        lines.append(f"  (first {limit} of {len(priced.lines)} late invoices; --report FILE)")
    return "\n".join(lines)


def interest_markdown(priced: InterestResult) -> str:
    result = priced.check
    lines = ["# invoice-clock price --interest", ""]
    lines += _header(result)
    lines += ["", texas_reading(result.overdue_day), ""]
    lines += ["| Group | Invoices | Invoiced | Statutory interest |", "|---|---:|---:|---:|"]
    for label, count, amount, interest in _interest_groups(priced):
        lines.append(f"| {label} | {number(count)} | {amount} | {interest} |")
    lines += ["", "## Rates used", ""]
    if priced.rates_used():
        lines += ["| Fiscal year | Rate | Late invoices | Source |", "|---|---:|---:|---|"]
        for rate, count in priced.rates_used():
            lines.append(
                f"| {rate.fiscal_year} (Sept. 1, {rate.fiscal_year - 1} to Aug. 31, "
                f"{rate.fiscal_year}) | {rate.percent}% | {number(count)} | {rate.source} |"
            )
    else:
        lines.append("None.")
    if priced.without_rate:
        lines += [
            "",
            f"No rate on file for {number(priced.without_rate)} late invoices: add the fiscal "
            "year with `--rates FILE` (`IC-027`).",
        ]
    lines += ["", "## Late invoices", ""]
    if not priced.lines:
        lines.append("None.")
        return "\n".join(lines) + "\n"
    lines += [
        "| Line | Record | Unit | Amount | Clock starts | Started by | Last on-time day | "
        "Paid, or open on | Days late | Rate | Interest | Recorded |",
        "|---:|---|---|---:|---|---|---|---|---:|---:|---:|---:|",
    ]
    for item in priced.lines:
        end = f"open on {item.end}" if item.open else str(item.end)
        rate_text = f"{item.rate.percent}%" if item.rate else "none on file"
        interest = money(item.interest) if item.interest is not None else "–"
        recorded = money(item.recorded) if item.recorded is not None else ""
        lines.append(
            f"| {item.line} | {_cell(item.record_id)} | {_cell(item.payer_unit)} | "
            f"{money(item.amount)} {item.currency} | {item.start} | {item.start_field} | "
            f"{item.last_on_time} | {end} | {item.days_late} | {rate_text} | {interest} | "
            f"{recorded} |"
        )
    return "\n".join(lines) + "\n"


INTEREST_COLUMNS = (
    "line",
    "record_id",
    "payer_unit",
    "currency",
    "amount",
    "clock_start",
    "started_by",
    "last_on_time_day",
    "status",
    "paid_or_as_of",
    "days_late",
    "fiscal_year",
    "rate_percent",
    "interest",
    "interest_recorded",
    "rate_source",
)


def _comment_lines(notes: list[str]) -> str:
    return "".join("# " + note.replace("\n", " ").replace("\r", " ") + "\n" for note in notes)


def interest_csv(priced: InterestResult) -> str:
    stream = io.StringIO()
    stream.write(_comment_lines(priced.check.export.notes))
    stream.write(
        f"# Late, undisputed invoices; overdue on day {priced.check.overdue_day}; simple interest "
        "at the rate of the state fiscal year in which the payment became overdue.\n"
    )
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(INTEREST_COLUMNS)
    for item in priced.lines:
        writer.writerow(
            [
                item.line,
                item.record_id,
                item.payer_unit,
                item.currency,
                f"{item.amount:.2f}",
                item.start,
                item.start_field,
                item.last_on_time,
                "open" if item.open else "paid",
                item.end,
                item.days_late,
                item.rate.fiscal_year if item.rate else "",
                item.rate.percent if item.rate else "",
                f"{item.interest:.2f}" if item.interest is not None else "",
                f"{item.recorded:.2f}" if item.recorded is not None else "",
                item.rate.source if item.rate else "",
            ]
        )
    return stream.getvalue()


def _calendar_summary(calendar: Calendar) -> str:
    gaps = calendar.gaps
    affected = [gap for gap in gaps if gap.late_days]
    longest = max(gaps, key=lambda gap: gap.longest_wait)
    days_total = sum(gap.late_days for gap in gaps)
    return (
        f"{len(affected)} of {len(gaps)} gaps between runs hold receipt days whose earliest "
        f"scheduled payment falls on or after day {calendar.overdue_day}: "
        f"{number(days_total)} receipt days in all. The longest wait the calendar sets is "
        f"{longest.longest_wait} days, for an invoice received on {longest.first_receipt} and "
        f"paid by the run of {longest.run.label} ({calendar.payment_column} "
        f"{longest.run.payment})."
    )


CALENDAR_NOTE = (
    "The calendar shows scheduled runs only. Every calendar day counts as a possible receipt "
    "day, and each wait runs from that day to the payment column, assuming the goods or service "
    "came first and the invoice was complete. Off-cycle payments, review time and disputes are "
    "not in the calendar. Receipts before the first cutoff and after the last are outside it."
)


def calendar_text(calendar: Calendar) -> str:
    lines = [
        f"invoice-clock calendar: {calendar.source} ({len(calendar.runs)} runs, "
        f"{calendar.cutoff_column} -> {calendar.payment_column}, overdue on day "
        f"{calendar.overdue_day})",
        _calendar_summary(calendar),
    ]
    for gap in calendar.gaps:
        if gap.late_days:
            lines.append(
                f"  received {gap.first_receipt} to {gap.last_late_receipt}: next run "
                f"{gap.run.label}, {calendar.payment_column} {gap.run.payment}, up to "
                f"{gap.longest_wait} days"
            )
    return "\n".join(lines)


def calendar_markdown(calendar: Calendar) -> str:
    lines = ["# invoice-clock calendar", ""]
    lines.append(
        f"File: `{calendar.source}` · Runs: {len(calendar.runs)} · Receipt cutoff: "
        f"`{calendar.cutoff_column}` · Payment: `{calendar.payment_column}` · Overdue on day "
        f"{calendar.overdue_day}"
    )
    lines += [f"> {note}" for note in calendar.notes]
    lines += ["", f"**{_calendar_summary(calendar)}**", ""]
    lines += [
        f"| Received from | Received to (cutoff) | Run | {calendar.payment_column} | "
        "Longest wait, days | Shortest wait, days | Receipt days on or after day "
        f"{calendar.overdue_day} |",
        "|---|---|---|---|---:|---:|---:|",
    ]
    for gap in calendar.gaps:
        late = "0"
        if gap.late_days:
            late = f"{gap.late_days} ({gap.first_receipt} to {gap.last_late_receipt})"
        lines.append(
            f"| {gap.first_receipt} | {gap.run.cutoff} | {_cell(gap.run.label)} | "
            f"{gap.run.payment} | {gap.longest_wait} | {gap.shortest_wait} | {late} |"
        )
    lines += ["", CALENDAR_NOTE]
    return "\n".join(lines) + "\n"


CALENDAR_COLUMNS = (
    "received_from",
    "received_to",
    "run",
    "payment",
    "longest_wait_days",
    "shortest_wait_days",
    "late_receipt_days",
    "last_late_receipt",
)


def calendar_csv(calendar: Calendar) -> str:
    stream = io.StringIO()
    stream.write(_comment_lines(calendar.notes))
    stream.write(
        f"# {calendar.cutoff_column} -> {calendar.payment_column}; overdue on day "
        f"{calendar.overdue_day}\n"
    )
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(CALENDAR_COLUMNS)
    for gap in calendar.gaps:
        writer.writerow(
            [
                gap.first_receipt,
                gap.run.cutoff,
                gap.run.label,
                gap.run.payment,
                gap.longest_wait,
                gap.shortest_wait,
                gap.late_days,
                gap.last_late_receipt or "",
            ]
        )
    return stream.getvalue()
