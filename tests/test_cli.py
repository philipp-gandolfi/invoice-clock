import json
import subprocess
import sys
from pathlib import Path

import pytest

from invoice_clock.cli import main

ROOT = Path(__file__).resolve().parent.parent
CITY = ROOT / "examples" / "model-city-2024h1.csv"
VENDOR = ROOT / "examples" / "vendor-view.csv"


def test_check_fails_on_the_model_export_and_writes_a_report(tmp_path: Path, capsys) -> None:
    report = tmp_path / "check.md"
    assert main(["check", str(CITY), "--report", str(report)]) == 1
    assert "FAIL: 43 errors on 43 rows" in capsys.readouterr().out
    text = report.read_text(encoding="utf-8")
    for rule in ("IC-001", "IC-002", "IC-003", "IC-004", "IC-005", "IC-006", "IC-007", "IC-008"):
        assert f"| {rule} |" in text
    assert "SYNTHETIC MODEL DATA" in text


def test_check_passes_on_the_vendor_view(capsys) -> None:
    assert main(["check", str(VENDOR)]) == 0
    assert capsys.readouterr().out.splitlines()[1].startswith("PASS")


def test_check_writes_json(tmp_path: Path) -> None:
    target = tmp_path / "check.json"
    main(["check", str(CITY), "--json", str(target)])
    data = json.loads(target.read_text(encoding="utf-8"))
    assert data["counts"]["error"] == 41 + 2  # both rows of each repeated record ID
    assert data["passed"] is False
    assert data["rows_outside_window"] == 10
    assert data["notes"][0] == "SYNTHETIC MODEL DATA. No real records."


def test_measure_labels_every_stretch(capsys, tmp_path: Path) -> None:
    target = tmp_path / "measure.json"
    assert main(["measure", str(CITY), "--json", str(target)]) == 0
    out = capsys.readouterr().out
    assert (
        "Left out: 43 rows with an error in check; 10 rows with paid_date outside the reporting "
        "window." in out
    )
    for stretch in ("intake", "review", "handoff", "finance", "department", "total", "vendor_wait"):
        assert stretch in out
    labels = [item["label"] for item in json.loads(target.read_text(encoding="utf-8"))["stretches"]]
    assert (
        "finance: finance_received_date -> paid_date, calendar days, n=1947, no date=0, "
        "left out=53" in labels
    )


def test_measure_in_business_days_with_holidays(tmp_path: Path, capsys) -> None:
    holidays = tmp_path / "holidays.txt"
    days = ["2024-01-01", "2024-01-15", "2024-02-19", "2024-05-27", "2024-06-19"]
    holidays.write_text("# US federal holidays, first half of 2024\n" + "\n".join(days) + "\n")
    assert main(["measure", str(CITY), "--days", "business", "--holidays", str(holidays)]) == 0
    assert "business days" in capsys.readouterr().out


def test_measure_by_unit_writes_a_section_per_unit(tmp_path: Path) -> None:
    report = tmp_path / "by-unit.md"
    main(["measure", str(CITY), "--by", "payer_unit", "--report", str(report)])
    text = report.read_text(encoding="utf-8")
    assert text.count("\n## Unit ") == 8


@pytest.mark.parametrize(
    "args, expected",
    [
        (["--fee", "3", "--days-earlier", "33"], ["34.2% simple", "40.1% compounded"]),
        (["--terms", "2/10 net 30"], ["37.2% simple", "44.6% compounded"]),
        (
            ["--fee", "3%", "--days-earlier", "33", "--rate", "4.05"],
            ["Reference rate for comparison: 4.05% a year"],
        ),
        (["--amount", "100000", "--days", "90", "--rate", "4.05"], ["costs 998.63 simple"]),
    ],
)
def test_price(args: list[str], expected: list[str], capsys) -> None:
    assert main(["price", *args]) == 0
    out = capsys.readouterr().out
    for text in expected:
        assert text in out


def test_price_offers_writes_a_table(tmp_path: Path) -> None:
    report = tmp_path / "offers.md"
    offers = ROOT / "examples" / "carrier-offers.csv"
    assert main(["price", "--offers", str(offers), "--rate", "4.05", "--report", str(report)]) == 0
    text = report.read_text(encoding="utf-8")
    assert "| Q1 | Broker 1 quick pay | 3% | 35 | 2 | 33 | 34.2% | 40.1% |" in text
    assert "> SYNTHETIC MODEL DATA. No real records." in text


@pytest.mark.parametrize(
    "args",
    [
        ["price", "--fee", "3"],
        ["price", "--amount", "100"],
        ["check"],
        ["check", str(CITY), "--window", "2024-06-30", "soon"],
    ],
)
def test_incomplete_commands_stop_with_status_2(args: list[str]) -> None:
    with pytest.raises(SystemExit) as stopped:
        main(args)
    assert stopped.value.code == 2


def test_a_missing_file_ends_with_status_2(capsys) -> None:
    assert main(["check", str(ROOT / "nowhere.csv")]) == 2
    assert "invoice-clock:" in capsys.readouterr().err


def test_impossible_prices_end_with_status_2(capsys) -> None:
    assert main(["price", "--fee", "100", "--days-earlier", "10"]) == 2
    assert main(["price", "--terms", "2/30 net 10"]) == 2
    assert main(["price", "--fee", "90", "--days-earlier", "1"]) == 2
    assert "outside the supported numeric range" in capsys.readouterr().err


def test_a_quotation_mark_that_is_never_closed_ends_with_status_2(tmp_path: Path, capsys) -> None:
    broken = tmp_path / "broken.csv"
    broken.write_text(
        "# profile: vendor\n"
        "record_id,payer_unit,payee_id,amount,currency,invoice_date,note\n"
        'A-1,Unit C,Vendor A,10.00,USD,2024-01-02,"left open\n'
        "A-2,Unit C,Vendor A,10.00,USD,2024-01-03,fine\n",
        encoding="utf-8",
    )
    assert main(["check", str(broken)]) == 2
    err = capsys.readouterr().err
    assert "the record that starts on line 3 cannot be read as CSV" in err
    assert "quotation mark" in err


def test_contract_lists_the_rules(capsys) -> None:
    assert main(["contract"]) == 0
    out = capsys.readouterr().out
    assert "IC-001" in out and "IC-008" in out


def test_the_package_runs_as_a_module() -> None:
    done = subprocess.run(
        [sys.executable, "-m", "invoice_clock", "--version"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert done.stdout.strip() == "invoice-clock 0.1.0"


def test_measure_by_unit_prints_each_unit(capsys) -> None:
    assert main(["measure", str(CITY), "--by", "payer_unit"]) == 0
    out = capsys.readouterr().out
    assert out.count("\nUnit ") == 8


def test_business_days_change_the_heading(capsys) -> None:
    main(["measure", str(CITY), "--days", "business"])
    assert "within 30 business days" in capsys.readouterr().out


def test_check_says_which_rules_it_could_not_apply(tmp_path: Path, capsys) -> None:
    bare = tmp_path / "bare.csv"
    lines = [
        line for line in VENDOR.read_text(encoding="utf-8").splitlines() if not line.startswith("#")
    ]
    bare.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert main(["check", str(bare), "--profile", "vendor"]) == 0
    assert "Not applied: IC-003 (the file has no export date)" in capsys.readouterr().out
    main(["measure", str(bare), "--profile", "vendor"])
    assert "open invoices are not aged" in capsys.readouterr().out


@pytest.mark.parametrize(
    "args",
    [
        ["check", str(CITY), "--window", "2024-06-30", "2024-01-01"],
        ["check", str(CITY), "--misuse-threshold", "50"],
        ["price", "--fee", "3", "--days-earlier", "inf"],
    ],
)
def test_impossible_options_end_with_status_2(args: list[str]) -> None:
    assert main(args) == 2


def test_a_negative_reference_rate_is_refused() -> None:
    with pytest.raises(SystemExit) as stopped:
        main(["price", "--fee", "3", "--days-earlier", "33", "--rate", "-1"])
    assert stopped.value.code == 2


def test_shares_never_round_a_gap_away() -> None:
    from invoice_clock.report import share

    assert (share(0.9954), share(0.004), share(1.0), share(0.0), share(0.39)) == (
        ">99%",
        "<1%",
        "100%",
        "0%",
        "39%",
    )


LA = ROOT / "examples" / "pass-through-la-synthetic.csv"
OFFERS = ROOT / "examples" / "carrier-offers.csv"


def _alias(source: Path, kind: str, folder: Path) -> Path:
    import os

    if kind == "same":
        return source
    target = folder / f"{kind}.out"
    if kind == "symlink":
        target.symlink_to(source)
    else:
        os.link(source, target)
    return target


@pytest.mark.parametrize("kind", ["same", "symlink", "hardlink"])
@pytest.mark.parametrize(
    "command",
    [
        ["check", "{input}", "--report", "{output}"],
        ["check", "{input}", "--json", "{output}"],
        ["measure", "{input}", "--report", "{output}"],
        ["measure", "{input}", "--json", "{output}"],
        ["aging", "{input}", "--as-of", "2026-03-04", "--report", "{output}"],
        ["aging", "{input}", "--as-of", "2026-03-04", "--csv", "{output}"],
        ["aging", "{input}", "--as-of", "2026-03-04", "--summary-csv", "{output}"],
    ],
)
def test_no_output_overwrites_the_input(tmp_path: Path, kind: str, command: list[str]) -> None:
    source = tmp_path / "input.csv"
    source.write_bytes(LA.read_bytes())
    before = source.read_bytes()
    output = _alias(source, kind, tmp_path)
    args = [part.format(input=source, output=output) for part in command]
    assert main(args) == 2
    assert source.read_bytes() == before


def test_no_output_overwrites_holidays_offers_or_another_output(tmp_path: Path) -> None:
    holidays = tmp_path / "holidays.txt"
    holidays.write_text("2024-01-15\n", encoding="utf-8")
    args = ["measure", str(VENDOR), "--days", "business", "--holidays", str(holidays)]
    assert main([*args, "--report", str(holidays)]) == 2
    assert holidays.read_text(encoding="utf-8") == "2024-01-15\n"
    offers = tmp_path / "offers.csv"
    offers.write_bytes(OFFERS.read_bytes())
    assert main(["price", "--offers", str(offers), "--report", str(offers)]) == 2
    assert offers.read_bytes() == OFFERS.read_bytes()
    first = tmp_path / "aging.md"
    first.write_text("", encoding="utf-8")
    second = _alias(first, "hardlink", tmp_path)
    aging_args = ["aging", str(LA), "--as-of", "2026-03-04"]
    assert main([*aging_args, "--report", str(first), "--csv", str(second)]) == 2
    distinct = ["--report", str(tmp_path / "a.md"), "--csv", str(tmp_path / "a.csv")]
    assert main([*aging_args, *distinct]) == 0
