import csv
import json
from pathlib import Path

import jsonschema
import pytest
import yaml

from invoice_clock.check import RULES, check
from invoice_clock.contract import (
    CHAIN,
    FIELDS,
    PROFILES,
    ContractError,
    parse_export,
    read_export,
)

ROOT = Path(__file__).resolve().parent.parent
CONTRACT = yaml.safe_load(
    (ROOT / "contract" / "invoice-clock.contract.yaml").read_text(encoding="utf-8")
)
SCHEMA = json.loads((ROOT / "contract" / "invoice-clock.schema.json").read_text(encoding="utf-8"))


def rows_of(name: str) -> list[dict[str, str]]:
    lines = (ROOT / "examples" / name).read_text(encoding="utf-8").splitlines()
    return list(csv.DictReader(line for line in lines if not line.startswith("#")))


def test_the_yaml_contract_and_the_code_name_the_same_fields() -> None:
    assert tuple(CONTRACT["fields"]) == FIELDS
    assert tuple(CONTRACT["chain"]) == CHAIN


def test_the_yaml_contract_and_the_code_agree_on_the_profiles() -> None:
    assert set(CONTRACT["profiles"]) == set(PROFILES)
    for name, profile in PROFILES.items():
        assert tuple(CONTRACT["profiles"][name]["required"]) == profile.required
        assert CONTRACT["profiles"][name]["anchor"] == profile.anchor


def test_the_yaml_contract_and_the_code_agree_on_the_rules() -> None:
    assert {
        rule: (entry["severity"], entry["title"]) for rule, entry in CONTRACT["rules"].items()
    } == (RULES)


def test_the_readme_lists_every_rule_as_the_code_names_it() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for rule, (severity, title) in RULES.items():
        assert f"| `{rule}` | {severity} | {title} |" in readme


def test_the_json_schema_is_itself_valid() -> None:
    jsonschema.Draft202012Validator.check_schema(SCHEMA)


def test_clean_model_rows_fit_the_payer_schema() -> None:
    result = check(read_export(ROOT / "examples" / "model-city-2024h1.csv"))
    bad = result.lines_with_errors()
    payer = {"$ref": "#/$defs/payerRecord", "$defs": SCHEMA["$defs"]}
    validator = jsonschema.Draft202012Validator(payer)
    first_data_line = 7  # five comment lines and the header come first
    for offset, record in enumerate(rows_of("model-city-2024h1.csv")):
        if offset + first_data_line not in bad:
            validator.validate(record)


def test_vendor_rows_fit_the_top_level_schema() -> None:
    validator = jsonschema.Draft202012Validator(SCHEMA)
    for record in rows_of("vendor-view.csv"):
        validator.validate(record)


def test_the_schema_refuses_a_date_in_us_format() -> None:
    record = rows_of("vendor-view.csv")[0] | {"invoice_date": "06/14/2024"}
    assert not jsonschema.Draft202012Validator(SCHEMA).is_valid(record)


def test_the_schema_refuses_what_the_code_refuses() -> None:
    validator = jsonschema.Draft202012Validator(SCHEMA, format_checker=jsonschema.FormatChecker())
    base = rows_of("vendor-view.csv")[0]
    for change in ({"invoice_date": "2024-02-30"}, {"amount": "0.00"}, {"amount": "-1"}):
        assert not validator.is_valid(base | change), change
    assert validator.is_valid(base | {"amount": "0.50"})


def test_every_example_file_says_it_is_synthetic() -> None:
    for path in (ROOT / "examples").glob("*.csv"):
        assert path.read_text(encoding="utf-8").startswith(
            "# SYNTHETIC MODEL DATA. No real records."
        ), path.name


def test_line_numbers_survive_quoted_cells_and_unicode_separators() -> None:
    text = (
        "# profile: vendor\n"
        "record_id,payer_unit,payee_id,amount,currency,invoice_date\n"
        '"A-1","Unit C","Vendor\nA",10.00,USD,2024-01-02\n'
        "A-2,Unit C,Vendor A,10.00,USD,2024-01-03\r\n"
    )
    export = parse_export(text, source="t.csv")
    assert [row.line for row in export.rows] == [3, 5]
    assert export.rows[0].get("payee_id") == "Vendor\nA"
    assert check(export).passed


@pytest.mark.parametrize(
    "text, message",
    [
        ("record_id;payer_unit;payee_id\n1;2;3\n", "semicolons"),
        (
            "record_id,payer_unit,payee_id,amount,currency,invoice_date,amount\n",
            "duplicate column",
        ),
    ],
)
def test_headers_that_cannot_be_read(text: str, message: str) -> None:
    with pytest.raises(ContractError, match=message):
        parse_export("# profile: vendor\n" + text, source="t.csv")


def test_a_quotation_mark_that_is_never_closed_does_not_swallow_the_next_row() -> None:
    text = (
        "# profile: vendor\n"
        "record_id,payer_unit,payee_id,amount,currency,invoice_date,note\n"
        'A-1,Unit C,Vendor A,10.00,USD,2024-01-02,"left open\n'
        "A-2,Unit C,Vendor A,10.00,USD,2024-01-03,fine\n"
    )
    with pytest.raises(ContractError, match="starts on line 3 cannot be read as CSV"):
        parse_export(text, source="t.csv")


def test_a_stray_quotation_mark_inside_a_value_stops_the_run() -> None:
    text = (
        "# profile: vendor\n"
        "record_id,payer_unit,payee_id,amount,currency,invoice_date\n"
        'A-1,Unit C,"Vendor" A,10.00,USD,2024-01-02\n'
    )
    with pytest.raises(ContractError, match="line 3"):
        parse_export(text, source="t.csv")


def test_a_file_that_is_not_utf8_is_refused_with_a_hint(tmp_path: Path) -> None:
    path = tmp_path / "excel.csv"
    path.write_bytes("record_id,payer_unit\nA-1,Café\n".encode("cp1252"))
    with pytest.raises(ContractError, match="not UTF-8"):
        read_export(path)


def test_digits_from_other_scripts_are_not_read_as_dates_or_amounts() -> None:
    text = (
        "# profile: vendor\n"
        "record_id,payer_unit,payee_id,amount,currency,invoice_date\n"
        "A-1,Unit C,Vendor A,١٠٠,USD,٢٠٢٤-٠١-٠٢\n"
    )
    rules = {finding.rule for finding in check(parse_export(text, source="t.csv")).findings}
    assert rules == {"IC-001", "IC-006"}
