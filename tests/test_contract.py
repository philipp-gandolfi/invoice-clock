import csv
import json
from pathlib import Path

import jsonschema
import yaml

from invoice_clock.check import RULES, check
from invoice_clock.contract import CHAIN, FIELDS, PROFILES, read_export

ROOT = Path(__file__).resolve().parent.parent
CONTRACT = yaml.safe_load((ROOT / "contract" / "invoice-clock.contract.yaml").read_text())
SCHEMA = json.loads((ROOT / "contract" / "invoice-clock.schema.json").read_text())


def rows_of(name: str) -> list[dict[str, str]]:
    lines = (ROOT / "examples" / name).read_text().splitlines()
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
    assert {rule: entry["severity"] for rule, entry in CONTRACT["rules"].items()} == {
        rule: severity for rule, (severity, _) in RULES.items()
    }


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


def test_every_example_file_says_it_is_synthetic() -> None:
    for path in (ROOT / "examples").glob("*.csv"):
        assert path.read_text().startswith("# SYNTHETIC MODEL DATA. No real records."), path.name
