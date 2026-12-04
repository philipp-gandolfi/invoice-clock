from datetime import date, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from invoice_clock.check import RULES, check
from invoice_clock.contract import ContractError, parse_export

HEADER = (
    "record_id,payer_unit,payee_id,payee_size,amount,currency,service_date,invoice_date,"
    "received_date,approved_date,finance_received_date,due_date,paid_date"
)
META = "# profile: payer\n# export_date: 2024-07-15\n# window: 2024-01-01..2024-06-30\n"
GOOD = (
    "P-1,Unit A,V-1,small,100.00,USD,2024-01-02,2024-01-05,2024-01-10,2024-01-20,2024-01-22,"
    "2024-03-05,2024-01-24"
)
COLUMNS = HEADER.split(",")


def row(**changes: str) -> str:
    values = dict(zip(COLUMNS, GOOD.split(","), strict=True))
    values.update(changes)
    return ",".join(values[column] for column in COLUMNS)


def run(*rows: str, meta: str = META, header: str = HEADER, **options: float):
    text = meta + header + "\n" + "\n".join(rows) + "\n"
    return check(parse_export(text, source="test.csv"), **options)  # type: ignore[arg-type]


def rules_of(result) -> list[str]:  # type: ignore[no-untyped-def]
    return sorted({finding.rule for finding in result.findings})


def test_a_clean_row_passes_without_findings() -> None:
    result = run(GOOD)
    assert result.passed
    assert result.findings == []


def test_every_rule_has_a_severity_and_a_meaning() -> None:
    assert set(RULES) == {f"IC-00{number}" for number in range(1, 9)}
    assert {severity for severity, _ in RULES.values()} == {"error", "warning", "info"}


@pytest.mark.parametrize(
    "changes, field",
    [
        ({"finance_received_date": ""}, "finance_received_date"),
        ({"received_date": "01/10/2024"}, "received_date"),
        ({"paid_date": "2024-02-30"}, "paid_date"),
        ({"currency": "usd"}, "currency"),
        ({"payee_size": "large"}, "payee_size"),
        ({"payer_unit": ""}, "payer_unit"),
        ({"service_date": "soon"}, "service_date"),
    ],
)
def test_ic001_missing_or_unreadable_values(changes: dict[str, str], field: str) -> None:
    result = run(row(**changes))
    assert not result.passed
    assert [(finding.rule, finding.field) for finding in result.findings] == [("IC-001", field)]


def test_ic001_a_row_with_too_few_cells() -> None:
    result = run(",".join(GOOD.split(",")[:-1]))
    assert ("IC-001", "(row)") in [(finding.rule, finding.field) for finding in result.findings]


def test_ic002_approval_after_receipt_in_finance() -> None:
    result = run(row(approved_date="2024-01-23"))
    assert rules_of(result) == ["IC-002"]
    assert result.findings[0].field == "finance_received_date"


def test_ic002_due_date_before_invoice_date() -> None:
    result = run(row(due_date="2024-01-01"))
    assert rules_of(result) == ["IC-002", "IC-008"]
    assert result.findings[0].field == "due_date"


def test_ic002_skips_a_missing_optional_date() -> None:
    assert run(row(approved_date="")).passed


def test_ic003_a_year_typo_in_the_payment_date() -> None:
    result = run(row(paid_date="2042-01-24", due_date="2042-12-31"))
    assert rules_of(result) == ["IC-003", "IC-004"]


def test_ic003_does_not_apply_to_a_due_date_in_the_future() -> None:
    assert run(row(due_date="2024-12-31")).passed


def test_ic004_payment_outside_the_reporting_window() -> None:
    result = run(row(paid_date="2024-07-02", due_date="2024-07-31"))
    assert rules_of(result) == ["IC-004"]
    assert result.passed


def test_ic004_a_date_long_before_the_window() -> None:
    result = run(row(service_date="2019-12-31"))
    assert rules_of(result) == ["IC-004"]


def unit_rows(count: int, unit: str = "Unit F") -> list[str]:
    return [
        row(record_id=f"F-{index}", payer_unit=unit, invoice_date="2024-01-10")
        for index in range(count)
    ]


def test_ic005_a_unit_that_types_the_receipt_date_into_the_invoice_date() -> None:
    result = run(*unit_rows(20))
    assert rules_of(result) == ["IC-005"]
    assert "Unit F" in result.findings[0].value
    assert result.passed


def test_ic005_needs_enough_rows() -> None:
    assert run(*unit_rows(19)).findings == []


def test_ic005_threshold_can_be_raised() -> None:
    rows = unit_rows(20)[:12] + [
        row(record_id=f"G-{index}", payer_unit="Unit F") for index in range(8)
    ]
    assert rules_of(run(*rows)) == ["IC-005"]
    assert run(*rows, misuse_threshold=0.7).findings == []


@pytest.mark.parametrize("amount", ["0", "0.00", "-1.00", "1,000.00", "", "12e3", "abc"])
def test_ic006_amounts_that_are_not_positive_numbers(amount: str) -> None:
    text_amount = f'"{amount}"' if "," in amount else amount
    result = run(row(amount=text_amount))
    assert rules_of(result) == ["IC-006"]


def test_ic007_a_record_id_that_appears_twice() -> None:
    result = run(GOOD, row(paid_date="2024-01-25"))
    assert rules_of(result) == ["IC-007"]
    assert "first seen on line 5" in result.findings[0].expected


def test_ic008_paid_after_the_due_date_is_a_notice_only() -> None:
    result = run(row(due_date="2024-01-23"))
    assert rules_of(result) == ["IC-008"]
    assert result.passed
    assert result.findings[0].value.startswith("1 days after")


def test_the_vendor_profile_accepts_open_invoices() -> None:
    meta = "# profile: vendor\n# export_date: 2024-07-15\n"
    header = "record_id,payer_unit,payee_id,amount,currency,invoice_date,due_date,paid_date"
    result = run("A-1,Unit C,Vendor A,500.00,USD,2024-05-01,2024-06-30,", meta=meta, header=header)
    assert result.passed


@pytest.mark.parametrize(
    "text, message",
    [
        (META + "record_id,payer_unit\nP-1,Unit A\n", "needs the column"),
        ("# profile: nobody\n" + HEADER + "\n", "unknown profile"),
        ("# window: 2024-06-30..2024-01-01\n" + HEADER + "\n", "window"),
        ("# export_date: 15.07.2024\n" + HEADER + "\n", "export_date"),
        ("# only a comment\n", "no header"),
    ],
)
def test_files_that_cannot_be_read_against_the_contract(text: str, message: str) -> None:
    with pytest.raises(ContractError, match=message):
        parse_export(text, source="test.csv")


def test_findings_come_errors_first_then_by_line() -> None:
    result = run(row(due_date="2024-01-23"), row(record_id="P-2", amount="0"))
    assert [finding.severity for finding in result.findings] == ["error", "info"]


@st.composite
def clean_rows(draw: st.DrawFn) -> str:
    paid = date(2024, 1, 1) + timedelta(days=draw(st.integers(0, 181)))
    gaps = [draw(st.integers(0, 60)) for _ in range(4)]
    finance = paid - timedelta(days=gaps[0])
    approved = finance - timedelta(days=gaps[1])
    received = approved - timedelta(days=gaps[2])
    invoice = received - timedelta(days=gaps[3])
    due = invoice + timedelta(days=draw(st.integers(0, 120)))
    amount = draw(st.decimals(min_value="0.01", max_value="10000000", places=2))
    return ",".join(
        [
            "P-1",
            "Unit A",
            "V-1",
            draw(st.sampled_from(["", "small", "mwdbe", "other"])),
            str(amount),
            "USD",
            "",
            invoice.isoformat(),
            received.isoformat(),
            approved.isoformat(),
            finance.isoformat(),
            due.isoformat(),
            paid.isoformat(),
        ]
    )


@given(clean_rows())
def test_rows_that_keep_the_contract_raise_no_error_and_no_warning(line: str) -> None:
    result = run(line)
    assert result.passed
    assert result.count("warning") == 0


def test_rules_that_need_metadata_say_they_were_not_applied() -> None:
    result = run(row(paid_date="2042-01-24", due_date="2042-12-31"), meta="")
    assert result.passed
    assert result.skipped == [
        "IC-003 (the file has no export date)",
        "IC-004 (the file has no reporting window)",
    ]
    assert run(GOOD).skipped == []


@pytest.mark.parametrize("threshold", [0, 1, 50, -0.1])
def test_a_misuse_threshold_outside_zero_and_one_is_refused(threshold: float) -> None:
    with pytest.raises(ValueError):
        run(GOOD, misuse_threshold=threshold)


def test_a_reversed_window_is_refused() -> None:
    with pytest.raises(ContractError):
        run(GOOD, meta="# window: 2024-06-30..2024-01-01\n")
