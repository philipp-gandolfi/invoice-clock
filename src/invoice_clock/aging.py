"""A reproducible calendar-day snapshot of open invoices, grouped by contract."""

from __future__ import annotations

import csv
import io
import statistics
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, localcontext

from invoice_clock.check import CheckResult
from invoice_clock.contract import PASS_THROUGH, parse_date

START_FIELDS = ("invoice_date", "submitted_date", "received_date", "funder_invoice_date")


@dataclass(frozen=True)
class AgedInvoice:
    line: int
    record_id: str
    payer_unit: str
    contract_id: str
    currency: str
    amount: Decimal
    start_date: date
    days_open: int


@dataclass(frozen=True)
class AgingResult:
    check: CheckResult
    as_of: date
    start_field: str
    end_field: str
    invoices: list[AgedInvoice]
    omitted: dict[str, int]


def aging(result: CheckResult, as_of: date, start_field: str = "submitted_date") -> AgingResult:
    """Age invoices open at close of as_of. Every input row gets one disposition."""
    export = result.export
    if export.profile.name != PASS_THROUGH:
        raise ValueError("aging needs the pass_through profile and a contract_id per invoice")
    if start_field not in START_FIELDS:
        raise ValueError(f"unsupported aging start field {start_field!r}")
    if export.export_date is None or as_of > export.export_date:
        raise ValueError("aging needs export_date on or after --as-of")
    end_field = "funder_paid_date" if start_field == "funder_invoice_date" else "paid_date"
    omitted = dict.fromkeys(("error", "missing_start", "not_yet_started", "settled_by_as_of"), 0)
    invoices: list[AgedInvoice] = []
    error_lines = result.lines_with_errors()
    for row in export.rows:
        if row.line in error_lines:
            omitted["error"] += 1
            continue
        start = parse_date(row.get(start_field))
        end = parse_date(row.get(end_field))
        if start is None:
            omitted["missing_start"] += 1
        elif start > as_of:
            omitted["not_yet_started"] += 1
        elif end is not None and end <= as_of:
            omitted["settled_by_as_of"] += 1
        else:
            invoices.append(
                AgedInvoice(
                    row.line,
                    row.get("record_id"),
                    row.get("payer_unit"),
                    row.get("contract_id"),
                    row.get("currency"),
                    Decimal(row.get("amount")),
                    start,
                    (as_of - start).days,
                )
            )
    invoices.sort(
        key=lambda item: (
            item.payer_unit,
            item.contract_id,
            item.currency,
            -item.days_open,
            item.record_id,
        )
    )
    return AgingResult(result, as_of, start_field, end_field, invoices, omitted)


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def contract_summaries(result: AgingResult) -> list[dict[str, str]]:
    groups: dict[tuple[str, str, str], list[AgedInvoice]] = {}
    for invoice in result.invoices:
        groups.setdefault((invoice.payer_unit, invoice.contract_id, invoice.currency), []).append(
            invoice
        )
    return [
        {
            "as_of": str(result.as_of),
            "payer_unit": payer,
            "contract_id": contract,
            "currency": currency,
            "open_invoices": str(len(invoices)),
            "open_invoice_face_value": _face_value(invoices),
            "median_days_open": f"{statistics.median(item.days_open for item in invoices):g}",
            "oldest_days_open": str(max(item.days_open for item in invoices)),
            "age_30_plus": str(sum(item.days_open >= 30 for item in invoices)),
            "pending_over_30": str(sum(item.days_open > 30 for item in invoices)),
            "explanation": "",
        }
        for (payer, contract, currency), invoices in sorted(groups.items())
    ]


def _face_value(invoices: list[AgedInvoice]) -> str:
    """Sum arbitrary supported decimal amounts without rounding their fractional digits."""
    integer_digits = max(1, max(item.amount.adjusted() + 1 for item in invoices))
    decimal_places = max(-int(item.amount.as_tuple().exponent) for item in invoices)
    with localcontext() as context:
        context.prec = integer_digits + decimal_places + len(str(len(invoices))) + 1
        return str(sum((item.amount for item in invoices), Decimal(0)))


def aging_markdown(result: AgingResult) -> str:
    export = result.check.export
    lines = [
        "# Open invoice report",
        "",
        f"File `{_cell(export.source)}`. As of {result.as_of}, close of day.",
        f"Calendar days from `{result.start_field}` to `as_of`.",
        f"An invoice is settled when `{result.end_field}` is on or before the cutoff.",
        "",
        *[f"> {note}" for note in export.notes],
        "",
        f"Included {len(result.invoices)} of {len(export.rows)} input rows. "
        + "Omitted "
        + ", ".join(f"{key}={value}" for key, value in result.omitted.items())
        + ".",
        "The historical snapshot includes rows across the file's entire reporting window.",
        "The 30+ flag starts at 30 days. The over-30 flag starts at 31 days.",
        "Face value totals cover fully unpaid invoices. Confirm remaining balances separately "
        "when an invoice has partial payments.",
        "",
        "## By contract",
        "",
        "| Payer unit | Contract | Currency | Open | Face value | Median days | Oldest days | "
        "30+ | Over 30 | Explanation |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for group in contract_summaries(result):
        keys = (
            "payer_unit",
            "contract_id",
            "currency",
            "open_invoices",
            "open_invoice_face_value",
            "median_days_open",
            "oldest_days_open",
            "age_30_plus",
            "pending_over_30",
            "explanation",
        )
        lines.append("| " + " | ".join(_cell(group[key]) for key in keys) + " |")
    lines += [
        "",
        "## Invoice detail",
        "",
        "| Line | Payer unit | Contract | Invoice | Currency | Face value | "
        "Start date | Days open | 30+ | Over 30 | Explanation |",
        "|---:|---|---|---|---|---:|---|---:|---|---|---|",
    ]
    for item in result.invoices:
        values = (
            str(item.line),
            item.payer_unit,
            item.contract_id,
            item.record_id,
            item.currency,
            str(item.amount),
            str(item.start_date),
            str(item.days_open),
            str(item.days_open >= 30).lower(),
            str(item.days_open > 30).lower(),
            "",
        )
        lines.append("| " + " | ".join(_cell(value) for value in values) + " |")
    return "\n".join(lines) + "\n"


def aging_csv(result: AgingResult, *, summary: bool = False) -> str:
    stream = io.StringIO(newline="")
    for note in result.check.export.notes:
        stream.write("# " + note.replace("\n", " ").replace("\r", " ") + "\n")
    stream.write(f"# calendar days: {result.start_field} -> as_of {result.as_of}\n")
    stream.write("# Open invoice face values. Fully unpaid invoices only.\n")
    stream.write("# omitted: " + ", ".join(f"{k}={v}" for k, v in result.omitted.items()) + "\n")
    rows = (
        contract_summaries(result)
        if summary
        else [
            {
                "as_of": str(result.as_of),
                "line": str(item.line),
                "payer_unit": item.payer_unit,
                "contract_id": item.contract_id,
                "record_id": item.record_id,
                "currency": item.currency,
                "amount": str(item.amount),
                "start_field": result.start_field,
                "start_date": str(item.start_date),
                "end_field": result.end_field,
                "days_open": str(item.days_open),
                "age_30_plus": str(item.days_open >= 30).lower(),
                "pending_over_30": str(item.days_open > 30).lower(),
                "explanation": "",
            }
            for item in result.invoices
        ]
    )
    headers = (
        (
            "as_of",
            "payer_unit",
            "contract_id",
            "currency",
            "open_invoices",
            "open_invoice_face_value",
            "median_days_open",
            "oldest_days_open",
            "age_30_plus",
            "pending_over_30",
            "explanation",
        )
        if summary
        else (
            "as_of",
            "line",
            "payer_unit",
            "contract_id",
            "record_id",
            "currency",
            "amount",
            "start_field",
            "start_date",
            "end_field",
            "days_open",
            "age_30_plus",
            "pending_over_30",
            "explanation",
        )
    )
    writer = csv.DictWriter(stream, fieldnames=headers, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()
