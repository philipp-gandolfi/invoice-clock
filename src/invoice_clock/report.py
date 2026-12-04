"""Render results as terminal text, Markdown and JSON."""

from __future__ import annotations

from typing import Any

from invoice_clock.check import RULES, SEVERITIES, CheckResult, Finding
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


def verdict(result: CheckResult) -> str:
    bad = len(result.lines_with_errors())
    clean = len(result.export.rows) - bad
    rest = f"{number(result.count('warning'))} warnings, {number(result.count('info'))} notices"
    if result.passed:
        return f"PASS: no errors, {rest}. All {number(clean)} rows count in measure."
    return (
        f"FAIL: {number(result.count('error'))} errors on {number(bad)} rows, {rest}. "
        f"{number(clean)} rows have no error and count in measure."
    )


def excluded_line(result: CheckResult) -> str:
    if result.passed:
        return "check: no errors; every row with the dates a stretch needs counts"
    return (
        f"check: {number(result.count('error'))} errors on "
        f"{number(len(result.lines_with_errors()))} rows; those rows are left out"
    )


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
        severity, meaning = RULES[rule]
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
        "profile": export.profile.name,
        "export_date": str(export.export_date) if export.export_date else None,
        "window": [str(day) for day in export.window] if export.window else None,
        "rows": len(export.rows),
        "passed": result.passed,
        "counts": {severity: result.count(severity) for severity in SEVERITIES},
        "rows_with_errors": len(result.lines_with_errors()),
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


def _open_note(result: CheckResult) -> str | None:
    export = result.export
    if export.profile.name == "vendor" and export.export_date is None:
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
            f"{'stretch':<12} {'from -> to':<44} {'n':>6} {'left out':>9} {'median':>7} "
            f"{'p90':>5} {within_heading(basis):>{width}}"
        )
        for item in stats:
            if item.group != group:
                continue
            span = f"{item.segment.start} -> {item.segment.end}"
            lines.append(
                f"{item.segment.name:<12} {span:<44} {number(item.n):>6} "
                f"{number(item.excluded):>9} {days(item.median):>7} {days(item.p90):>5} "
                f"{share(item.within_30):>{width}}"
            )
    if _open_note(result):
        lines.append(str(_open_note(result)))
    lines.append(MEASURE_NOTE)
    return "\n".join(lines)


def measure_markdown(stats: list[SegmentStats], result: CheckResult, basis: str) -> str:
    lines = ["# invoice-clock measure", ""]
    lines += _header(result)
    lines += [
        "",
        f"Unit: {basis} days. Rows with an error in `check` are left out; each line says how many.",
        "",
    ]
    groups = sorted({item.group for item in stats if item.group is not None})
    for group in [None, *groups]:
        if group is not None:
            lines += ["", f"## {group}", ""]
        lines += [
            "| Stretch | Measures | From → to | n | Left out | Median | 90th percentile | "
            f"{within_heading(basis).capitalize()} |",
            "|---|---|---|---:|---:|---:|---:|---:|",
        ]
        for item in stats:
            if item.group != group:
                continue
            lines.append(
                f"| {item.segment.name} | {item.segment.meaning} | {item.segment.start} → "
                f"{item.segment.end} | {number(item.n)} | {number(item.excluded)} | "
                f"{days(item.median)} | {days(item.p90)} | {share(item.within_30)} |"
            )
    if _open_note(result):
        lines += ["", str(_open_note(result))]
    lines += ["", MEASURE_NOTE]
    return "\n".join(lines) + "\n"


def measure_json(stats: list[SegmentStats], result: CheckResult) -> dict[str, Any]:
    return {
        "file": result.export.source,
        "profile": result.export.profile.name,
        "stretches": [
            {
                "stretch": item.segment.name,
                "from": item.segment.start,
                "to": item.segment.end,
                "group": item.group,
                "basis": item.basis,
                "n": item.n,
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
        lines.append(
            f"Reference rate {percent(reference, 2)} a year: the simple cost is "
            f"{cost.simple / reference:.1f} times as high"
        )
    return "\n".join(lines)


def wait_text(cost: WaitCost) -> str:
    return (
        f"Waiting {cost.days:g} days on {cost.amount:,.2f} at {percent(cost.annual_rate, 2)} "
        f"a year costs {cost.simple:,.2f} simple or {cost.compound:,.2f} compounded"
    )


def offers_markdown(offers: list[Offer], source: str, reference: float | None = None) -> str:
    lines = [
        "# invoice-clock price",
        "",
        f"File: `{source}` · Offers: {len(offers)}",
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
        lines += [
            "",
            f"Reference rate: {percent(reference, 2)} a year. The cheapest offer's simple yearly "
            f"cost is {min(o.cost.simple for o in offers) / reference:.1f} times that rate.",
        ]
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
