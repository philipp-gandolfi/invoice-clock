"""Acceptance checks for the added profile and historical snapshots."""

import csv
import io
import json
from datetime import date, timedelta
from pathlib import Path

import jsonschema
import pytest
import yaml
from hypothesis import given
from hypothesis import strategies as st

from invoice_clock.aging import aging, aging_csv, aging_markdown, contract_summaries
from invoice_clock.check import ALL_RULES, PASS_THROUGH_RULES, RULES, check
from invoice_clock.cli import main
from invoice_clock.contract import FIELDS, ContractError, parse_export
from invoice_clock.measure import measure

ROOT = Path(__file__).resolve().parent.parent
BASE = {
    "record_id": "SYNTHETIC-1",
    "payer_unit": "Intermediary",
    "payee_id": "Provider-A",
    "contract_id": "CONTRACT-A",
    "amount": "100.00",
    "currency": "USD",
    "service_period_end": "2026-01-31",
    "invoice_date": "2026-02-01",
    "submitted_date": "2026-02-05",
    "received_date": "2026-02-08",
    "funder_id": "Funder-A",
    "funder_invoice_date": "2026-02-12",
    "funder_paid_date": "2026-03-15",
    "paid_date": "2026-03-20",
    "funding_basis": "reimbursement",
}


def export(*changes: dict[str, str], window: str = ""):
    stream = io.StringIO()
    stream.write("# SYNTHETIC MODEL DATA. No real records.\n")
    stream.write("# profile: pass_through\n# export_date: 2026-06-30\n")
    if window:
        stream.write(f"# window: {window}\n")
    writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(BASE | change for change in changes or ({},))
    return parse_export(stream.getvalue())


def test_profile_rules_schema_and_readme_agree() -> None:
    contract = yaml.safe_load((ROOT / "contract/invoice-clock.contract.yaml").read_text())
    assert {k: (v["severity"], v["title"]) for k, v in contract["extension_rules"].items()} == (
        PASS_THROUGH_RULES
    )
    assert set(RULES) == {f"IC-{n:03d}" for n in range(1, 9)}
    for rule, (severity, title) in ALL_RULES.items():
        assert f"| `{rule}` | {severity} | {title} |" in (ROOT / "README.md").read_text()
    schema = json.loads((ROOT / "contract/pass-through.schema.json").read_text())
    validator = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
    validator.validate(BASE)
    for change in (
        {"contract_id": ""},
        {"advance_date": "2026-02-30"},
        {"funding_basis": "unknown"},
    ):
        assert not validator.is_valid(BASE | change)


@pytest.mark.parametrize(
    "change, rule",
    [
        ({"service_period_end": "2026-02-06"}, "IC-009"),
        ({"funder_paid_date": "2026-02-11"}, "IC-010"),
        ({"funder_id": ""}, "IC-011"),
        ({"funder_invoice_date": "2026-02-04"}, "IC-012"),
        ({"paid_date": "2026-03-14"}, "IC-012"),
        ({"advance_date": "2026-01-01"}, "IC-013"),
        ({"advance_date": "2026-03-21", "funding_basis": "advance"}, "IC-013"),
        ({"submission_due_date": "2026-02-04"}, "IC-014"),
        (
            {
                "funding_basis": "advance",
                "advance_due_date": "2026-01-01",
                "advance_date": "2026-01-27",
            },
            "IC-015",
        ),
        ({"funder_invoice_date": "2026-07-01"}, "IC-003"),
        ({"funder_invoice_date": "not-a-date"}, "IC-001"),
    ],
)
def test_profile_validation(change, rule) -> None:
    assert rule in {item.rule for item in check(export(change)).findings}


def test_new_scheduled_dates_can_be_in_the_future() -> None:
    assert check(
        export({"submission_due_date": "2027-01-01", "advance_due_date": "2027-01-01"})
    ).passed


def test_advances_can_precede_invoices() -> None:
    result = check(
        export(
            {
                "funding_basis": "advance",
                "advance_date": "2026-01-01",
                "funder_invoice_date": "2026-01-01",
                "funder_paid_date": "2026-01-01",
            }
        )
    )
    assert result.passed
    stats = {item.segment.name: item for item in measure(result)}
    assert stats["intermediary_review"].n == stats["intermediary_payment"].n == 0
    assert stats["vendor_wait"].median == 47


def test_complete_receipt_and_initial_submission_are_distinct() -> None:
    stats = {item.segment.name: item for item in measure(check(export()))}
    assert stats["provider_submission"].median == 5
    assert stats["intermediary_review"].median == 7
    assert stats["funder_wait"].median == 31
    assert stats["intermediary_payment"].median == 5


def test_historical_snapshot_and_boundary_flags() -> None:
    snapshot = aging(check(export()), date(2026, 3, 7))
    assert snapshot.invoices[0].days_open == 30
    assert snapshot.omitted["settled_by_as_of"] == 0
    rows = list(
        csv.DictReader(
            line for line in aging_csv(snapshot).splitlines() if not line.startswith("#")
        )
    )
    assert rows[0]["age_30_plus"] == "true"
    assert rows[0]["pending_over_30"] == "false"
    assert rows[0]["explanation"] == ""
    assert "SYNTHETIC" in aging_markdown(snapshot)
    assert not aging(check(export()), date(2026, 3, 20)).invoices


def test_dispositions_currency_and_window() -> None:
    result = check(
        export(
            {"record_id": "A", "paid_date": "", "currency": "USD"},
            {"record_id": "B", "paid_date": "", "currency": "EUR"},
            {"record_id": "C", "submitted_date": "", "paid_date": ""},
            {"record_id": "D", "amount": "0", "paid_date": ""},
            {"record_id": "E"},
            window="2026-05-01..2026-06-30",
        )
    )
    snapshot = aging(result, date(2026, 4, 1))
    assert len(snapshot.invoices) == 2
    assert sum(snapshot.omitted.values()) + len(snapshot.invoices) == 5
    assert {item["currency"] for item in contract_summaries(snapshot)} == {"USD", "EUR"}
    assert snapshot.omitted == {
        "error": 1,
        "missing_start": 1,
        "not_yet_started": 0,
        "settled_by_as_of": 1,
    }


def test_funder_snapshot_uses_its_own_settlement_endpoint() -> None:
    result = check(export({"paid_date": "", "funder_paid_date": "2026-03-15"}))
    assert aging(result, date(2026, 3, 14), "funder_invoice_date").invoices[0].days_open == 30
    assert not aging(result, date(2026, 3, 15), "funder_invoice_date").invoices


def test_duplicate_rows_are_all_excluded() -> None:
    snapshot = aging(check(export({"paid_date": ""}, {"paid_date": ""})), date(2026, 4, 1))
    assert not snapshot.invoices and snapshot.omitted["error"] == 2


def test_snapshot_refuses_unobserved_future_or_missing_export_date() -> None:
    with pytest.raises(ValueError, match="export_date"):
        aging(check(export()), date(2026, 7, 1))
    data = export()
    data.export_date = None
    with pytest.raises(ValueError, match="export_date"):
        aging(check(data), date(2026, 3, 1))


@given(st.integers(min_value=0, max_value=120))
def test_open_age_matches_calendar_difference_at_every_cutoff(days) -> None:
    start = date(2026, 2, 5)
    snapshot = aging(check(export({"paid_date": ""})), start + timedelta(days=days))
    assert snapshot.invoices[0].days_open == days


def test_cli_writes_both_csvs_and_reports_input_errors(tmp_path: Path) -> None:
    source = tmp_path / "input.csv"
    source.write_bytes((ROOT / "examples/pass-through-la-synthetic.csv").read_bytes())
    detail, summary, markdown = [tmp_path / name for name in ("detail.csv", "sum.csv", "out.md")]
    assert (
        main(
            [
                "aging",
                str(source),
                "--as-of",
                "2026-03-04",
                "--csv",
                str(detail),
                "--summary-csv",
                str(summary),
                "--report",
                str(markdown),
            ]
        )
        == 0
    )
    assert "SYNTHETIC" in detail.read_text()
    assert "contract_id" in summary.read_text()
    assert "Explanation" in markdown.read_text()
    assert main(["aging", str(source), "--as-of", "2026-07-01"]) == 2
    assert main(["aging", str(source), "--as-of", "2026-03-04", "--csv", str(source)]) == 2
    source.write_text(source.read_text().replace("1000.00", "0", 1))
    assert main(["aging", str(source), "--as-of", "2026-03-04"]) == 1


def test_pass_through_csv_is_strict() -> None:
    with pytest.raises(ContractError, match="line 3"):
        parse_export("# profile: pass_through\n" + ",".join(FIELDS) + '\n"unclosed\n')


def test_contract_totals_keep_payers_separate_and_decimal_amounts_exact() -> None:
    result = check(
        export(
            {
                "record_id": "A",
                "payer_unit": "A",
                "paid_date": "",
                "amount": "10000000000000000000000000000.01",
            },
            {"record_id": "B", "payer_unit": "A", "paid_date": "", "amount": "0.02"},
            {"record_id": "C", "payer_unit": "B", "paid_date": "", "amount": "0.03"},
        )
    )
    groups = contract_summaries(aging(result, date(2026, 4, 1)))
    assert len(groups) == 2
    assert groups[0]["open_invoice_face_value"] == "10000000000000000000000000000.03"
    assert groups[1]["open_invoice_face_value"] == "0.03"
