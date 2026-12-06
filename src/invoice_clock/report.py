"""Render results as terminal text, Markdown and JSON."""

from __future__ import annotations

from typing import Any

from invoice_clock.check import ALL_RULES, SEVERITIES, CheckResult, Finding
from invoice_clock.measure import SegmentStats
from invoice_clock.price import Offer, OfferCost, WaitCost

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


def verdict(result: CheckResult) -> str:
    bad = len(result.lines_with_errors())
    counted = len(result.export.rows) - len(result.lines_left_out())
    rest = f"{number(result.count('warning'))} warnings, {number(result.count('info'))} notices"
    tail = f"{number(counted)} rows count in measure"
    if _outside_phrase(result):
        tail += f"; {_outside_phrase(result)} and are left out"
    if result.passed:
        return f"PASS: no errors, {rest}. {tail}."
    return f"FAIL: {number(result.count('error'))} errors on {number(bad)} rows, {rest}. {tail}."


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
COLUMNS_NOTE = (
    "n counts the rows measured, no date the rows without an error that lack a date the "
    "stretch needs, and left out the rows set aside above. Medians, percentiles and the "
    "30-day share cover the measured rows only."
)


def _open_note(result: CheckResult) -> str | None:
    export = result.export
    if export.profile.name in ("vendor", "pass_through") and export.export_date is None:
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
    lines.append(PASS_THROUGH_NOTE if export.profile.name == "pass_through" else MEASURE_NOTE)
    return "\n".join(lines)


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
    note = PASS_THROUGH_NOTE if result.export.profile.name == "pass_through" else MEASURE_NOTE
    lines += ["", note]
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
