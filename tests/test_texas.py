"""The texas profile, statutory interest and the payment calendar."""

import csv
import io
import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import jsonschema
import pytest
import yaml
from hypothesis import given
from hypothesis import strategies as st

from invoice_clock import texas
from invoice_clock.check import ALL_RULES, TEXAS_RULES, check
from invoice_clock.cli import main
from invoice_clock.contract import FIELDS, PROFILES, Row, parse_export, read_export
from invoice_clock.interest import statutory_interest
from invoice_clock.measure import measure
from invoice_clock.schedule import read_calendar

ROOT = Path(__file__).resolve().parent.parent
MODEL = ROOT / "examples" / "texas-model-county-synthetic.csv"
CALENDAR = ROOT / "examples" / "public" / "harris-county-payment-calendar-2027.csv"
BASE = {
    "record_id": "TX-1",
    "payer_unit": "Unit A",
    "payee_id": "V-0001",
    "amount": "10000.00",
    "currency": "USD",
    "invoice_date": "2026-06-01",
    "received_date": "2026-06-03",
    "goods_received_date": "2026-06-01",
    "paid_date": "2026-07-03",
}


def export(*changes: dict[str, str], export_date: str = "2026-12-31"):
    stream = io.StringIO()
    stream.write("# SYNTHETIC MODEL DATA. No real records.\n")
    stream.write(f"# profile: texas\n# export_date: {export_date}\n")
    writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(BASE | change for change in changes or ({},))
    return parse_export(stream.getvalue())


def rules(*changes: dict[str, str], export_date: str = "2026-12-31", **options) -> list[str]:
    result = check(export(*changes, export_date=export_date), **options)
    return [finding.rule for finding in result.findings]


def row(**values: str) -> Row:
    return Row(1, values, len(values))


# The contract, the YAML file and the README name the same rules.


def test_rules_yaml_and_readme_agree() -> None:
    contract = yaml.safe_load((ROOT / "contract/invoice-clock.contract.yaml").read_text())
    assert {k: (v["severity"], v["title"]) for k, v in contract["texas_rules"].items()} == (
        TEXAS_RULES
    )
    assert set(TEXAS_RULES) == {f"IC-{n:03d}" for n in range(20, 29)}
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for rule, (severity, title) in TEXAS_RULES.items():
        assert f"| `{rule}` | {severity} | {title} |" in readme
    assert contract["profiles"]["texas"]["required"] == list(PROFILES["texas"].required)


def test_texas_rules_apply_to_the_texas_profile_only() -> None:
    texas_counts = check(export()).by_rule()
    assert set(TEXAS_RULES) <= set(texas_counts)
    payer = check(read_export(ROOT / "examples" / "model-city-2024h1.csv")).by_rule()
    assert not set(TEXAS_RULES) & set(payer)
    assert set(ALL_RULES) >= set(texas_counts)


# The clock.


def test_the_clock_starts_at_the_latest_of_the_three_dates() -> None:
    started = texas.clock(
        row(
            received_date="2026-06-03",
            goods_received_date="2026-06-10",
            service_completed_date="2026-06-05",
        )
    )
    assert started is not None
    assert (started.start, started.start_field) == (date(2026, 6, 10), "goods_received_date")
    assert started.last_on_time == date(2026, 7, 10)
    assert started.overdue == date(2026, 7, 11)


def test_a_tie_is_named_after_the_invoice_receipt() -> None:
    started = texas.clock(row(received_date="2026-06-03", goods_received_date="2026-06-03"))
    assert started is not None and started.start_field == "received_date"


def test_the_46th_day_rule_and_a_missing_receipt() -> None:
    started = texas.clock(row(received_date="2026-06-03"), overdue_day=46)
    assert started is not None and started.overdue == date(2026, 7, 19)
    assert texas.clock(row(goods_received_date="2026-06-03")) is None
    with pytest.raises(ValueError, match="31 or 46"):
        texas.clock(row(received_date="2026-06-03"), overdue_day=30)


@pytest.mark.parametrize(
    "day, year",
    [(date(2026, 8, 31), 2026), (date(2026, 9, 1), 2027), (date(2027, 1, 1), 2027)],
)
def test_the_state_fiscal_year_starts_on_september_1(day: date, year: int) -> None:
    assert texas.fiscal_year(day) == year


def test_interest_is_simple_and_rounded_half_up() -> None:
    assert texas.statutory_interest(Decimal("10000"), Decimal("8.5"), 10) == Decimal("23.29")
    assert texas.statutory_interest(Decimal("365"), Decimal("1"), 1) == Decimal("0.01")
    assert texas.statutory_interest(Decimal("182.5"), Decimal("1"), 1) == Decimal("0.01")
    assert texas.statutory_interest(Decimal("100"), Decimal("8.5"), 0) == Decimal("0.00")
    with pytest.raises(ValueError):
        texas.statutory_interest(Decimal("100"), Decimal("8.5"), -1)


def test_the_rate_follows_the_day_the_payment_became_overdue() -> None:
    august = texas.clock(row(received_date="2026-08-01"))  # last on-time day Aug. 31
    assert august is not None
    rate = texas.rate_for(august, texas.RATES)
    assert rate is not None and rate.fiscal_year == 2027 and rate.percent == Decimal("7.75")
    july = texas.clock(row(received_date="2026-07-31"))  # overdue Aug. 31
    assert july is not None
    rate = texas.rate_for(july, texas.RATES)
    assert rate is not None and rate.percent == Decimal("8.50")


@given(
    received=st.dates(min_value=date(2020, 1, 1), max_value=date(2030, 12, 31)),
    offset=st.integers(min_value=-60, max_value=60),
    paid_after=st.integers(min_value=0, max_value=400),
)
def test_the_clock_never_starts_before_receipt_and_lateness_never_goes_negative(
    received: date, offset: int, paid_after: int
) -> None:
    goods = received + timedelta(days=offset)
    started = texas.clock(row(received_date=str(received), goods_received_date=str(goods)))
    assert started is not None
    assert started.start == max(received, goods)
    late = texas.days_late(started, started.start + timedelta(days=paid_after))
    assert late == max(0, paid_after - 30)


@given(
    amount=st.decimals(min_value=0, max_value=10**7, places=2),
    percent=st.decimals(min_value=0, max_value=20, places=2),
    days=st.integers(min_value=0, max_value=3650),
)
def test_interest_never_shrinks_with_another_day(amount, percent, days) -> None:
    one = texas.statutory_interest(amount, percent, days)
    assert one >= 0
    assert texas.statutory_interest(amount, percent, days + 1) >= one


# The rules.


def test_paid_on_the_last_on_time_day_is_on_time_and_the_next_day_is_late() -> None:
    assert "IC-023" not in rules({"paid_date": "2026-07-03"})
    findings = check(export({"paid_date": "2026-07-04"})).findings
    late = [finding for finding in findings if finding.rule == "IC-023"]
    assert len(late) == 1
    assert late[0].value.startswith("1 day after the last on-time day 2026-07-03")
    assert "received_date 2026-06-03 starts the clock" in late[0].value


def test_the_rules_report_what_they_name() -> None:
    assert rules({"dispute_notice_date": "2026-06-01"})[0] == "IC-020"
    assert not check(export({"dispute_notice_date": "2026-06-01"})).passed
    assert "IC-021" in rules({"goods_received_date": "2026-07-10", "paid_date": "2026-07-05"})
    assert "IC-022" in rules({"goods_received_date": ""})
    assert "IC-022" not in rules(
        {"goods_received_date": "", "service_completed_date": "2026-06-02"}
    )
    open_late = rules({"paid_date": ""}, export_date="2026-07-20")
    assert "IC-024" in open_late and "IC-023" not in open_late
    assert "IC-024" not in rules({"paid_date": ""}, export_date="2026-07-03")


def test_a_dispute_notice_is_reported_and_keeps_the_invoice_out_of_lateness() -> None:
    found = rules({"dispute_notice_date": "2026-06-10", "paid_date": "2026-09-01"})
    assert "IC-025" in found and "IC-023" not in found and "IC-026" not in found
    assert "IC-026" in rules({"dispute_notice_date": "2026-06-25"})
    assert "IC-026" not in rules({"dispute_notice_date": "2026-06-24"})


def test_a_missing_rate_is_a_warning_until_a_rates_file_adds_it(tmp_path: Path) -> None:
    late_2028 = {
        "received_date": "2027-09-01",
        "goods_received_date": "",
        "paid_date": "2027-11-01",
    }
    result = check(export(late_2028, export_date="2027-12-31"))
    assert [f.rule for f in result.findings if f.severity == "warning"] == ["IC-027"]
    rates = tmp_path / "rates.csv"
    rates.write_text("fiscal_year,rate_percent,source\n2028,7.00,test value\n", encoding="utf-8")
    result = check(export(late_2028, export_date="2027-12-31"), rates=texas.read_rates(rates))
    assert "IC-027" not in [finding.rule for finding in result.findings]


def test_recorded_interest_is_compared_with_the_computed_amount() -> None:
    # Paid 2026-07-13: ten days late at 8.50% on 10,000.00 is 23.29.
    paid = {"paid_date": "2026-07-13"}
    assert "IC-028" not in rules(paid | {"interest_paid": "23.29"})
    finding = [
        f for f in check(export(paid | {"interest_paid": "25.62"})).findings if f.rule == "IC-028"
    ]
    assert finding and finding[0].value == "recorded 25.62, computed 23.29"
    assert finding[0].expected == "23.29: 10 days at 8.50% on 10000.00"
    assert "IC-028" not in rules({"interest_paid": "0.00"})
    assert "IC-028" in rules({"interest_paid": "5.00"})
    assert "IC-028" not in rules(paid | {"interest_paid": ""})


@pytest.mark.parametrize("value", ["-1.00", "abc", "1,000.00", "+3"])
def test_unreadable_interest_is_an_error(value: str) -> None:
    assert "IC-001" in rules({"interest_paid": value})


def test_the_check_refuses_an_overdue_day_the_statute_does_not_name() -> None:
    with pytest.raises(ValueError, match="31 or 46"):
        check(export(), overdue_day=45)


# Interest and measure.


def test_statutory_interest_sorts_every_row_into_one_group() -> None:
    rows = (
        {"record_id": "A", "paid_date": "2026-07-03"},
        {"record_id": "B", "paid_date": "2026-07-13", "interest_paid": "23.29"},
        {"record_id": "C", "paid_date": "", "received_date": "2026-12-15"},
        {"record_id": "D", "paid_date": "", "received_date": "2026-08-01"},
        {"record_id": "E", "dispute_notice_date": "2026-06-10", "paid_date": "2026-09-01"},
        {"record_id": "F", "amount": "0"},
    )
    priced = statutory_interest(check(export(*rows)))
    assert (priced.on_time, priced.open_within, priced.disputed, priced.left_out) == (1, 1, 1, 1)
    assert [line.record_id for line in priced.paid_late] == ["B"]
    assert priced.paid_late[0].interest == Decimal("23.29")
    assert priced.paid_late[0].recorded == Decimal("23.29")
    (open_line,) = priced.open_late
    assert (open_line.record_id, open_line.open, open_line.end) == ("D", True, date(2026, 12, 31))
    assert open_line.days_late == 122 and open_line.rate is not None
    assert open_line.rate.fiscal_year == 2027


def test_interest_needs_the_texas_profile() -> None:
    with pytest.raises(ValueError, match="texas profile"):
        statutory_interest(check(read_export(ROOT / "examples" / "vendor-view.csv")))


def test_the_statutory_stretch_measures_from_the_clock_start() -> None:
    result = check(
        export({"paid_date": "2026-07-03"}, {"record_id": "B", "paid_date": "2026-07-04"})
    )
    stretch = {item.segment.name: item for item in measure(result)}["statutory"]
    assert (stretch.n, stretch.median, stretch.within_30) == (2, 30.5, 0.5)


def test_the_model_county_matches_its_reports() -> None:
    result = check(read_export(MODEL))
    assert result.count("error") == 4
    priced = statutory_interest(result)
    assert len(priced.paid_late) > 0 and len(priced.open_late) > 0
    assert {rate.fiscal_year for rate, _ in priced.rates_used()} == {2026, 2027}
    share_late = len(priced.paid_late) / (len(priced.paid_late) + priced.on_time)
    assert 0.10 < share_late < 0.20


def test_texas_rows_without_an_error_fit_the_schema() -> None:
    schema = json.loads((ROOT / "contract" / "texas.schema.json").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    validator = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
    result = check(read_export(MODEL))
    bad = result.lines_with_errors()
    for item in result.export.rows:
        if item.line not in bad:
            validator.validate({key: value for key, value in item.values.items() if value})
    for change in ({"interest_paid": "-1"}, {"received_date": ""}):
        record = {k: v for k, v in (BASE | change).items() if v or k == "received_date"}
        if change.get("received_date") == "":
            record.pop("received_date")
        assert not validator.is_valid(record), change


# The payment calendar.


def write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def test_the_calendar_counts_the_receipt_days_paid_on_or_after_day_31(tmp_path: Path) -> None:
    calendar = read_calendar(
        write(
            tmp_path / "c.csv",
            "# A test calendar\ncutoff_date,payment_date\n"
            "2027-01-04,2027-01-19\n2027-01-15,2027-02-01\n2027-01-29,2027-02-20\n",
        )
    )
    first, second = calendar.gaps
    assert (first.first_receipt, first.longest_wait, first.shortest_wait) == (
        date(2027, 1, 5),
        27,
        17,
    )
    assert first.late_days == 0 and first.last_late_receipt is None
    # Received Jan. 16 to 29, paid Feb. 20: days up to Jan. 20 wait 31 days or more.
    assert (second.longest_wait, second.late_days) == (35, 5)
    assert second.last_late_receipt == date(2027, 1, 20)
    assert calendar.notes == ["A test calendar"]


@pytest.mark.parametrize(
    "body, message",
    [
        ("cutoff_date,payment_date\n2027-01-04,2027-01-19\n", "at least two runs"),
        ("cutoff_date,payment_date\n2027-01-04,2027-01-03\n2027-02-01,2027-02-05\n", "before"),
        (
            "cutoff_date,payment_date\n2027-02-04,2027-02-19\n2027-01-04,2027-01-19\n",
            "date order",
        ),
        ("cutoff_date,payment_date\n01/04/2027,2027-01-19\n2027-02-01,2027-02-05\n", "ISO dates"),
        ("cutoff,payment_date\n2027-01-04,2027-01-19\n", "needs the column"),
    ],
)
def test_a_calendar_that_cannot_be_read(tmp_path: Path, body: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        read_calendar(write(tmp_path / "c.csv", body))
    assert main(["calendar", str(tmp_path / "c.csv")]) == 2


def test_the_published_2027_schedule_as_the_case_study_cites_it() -> None:
    calendar = read_calendar(CALENDAR)
    assert len(calendar.runs) == 21
    lines = [line for line in CALENDAR.read_text(encoding="utf-8").splitlines() if line[:1] != "#"]
    records = list(csv.DictReader(lines))
    to_court = {
        (date.fromisoformat(r["court_date"]) - date.fromisoformat(r["cutoff_date"])).days
        for r in records
    }
    to_settlement = {
        (date.fromisoformat(r["payment_date"]) - date.fromisoformat(r["court_date"])).days
        for r in records
    }
    assert (min(to_court), max(to_court)) == (10, 13)  # TX-010
    assert (min(to_settlement), max(to_settlement)) == (2, 5)  # TX-010
    gaps = calendar.gaps
    assert sum(1 for gap in gaps if gap.late_days) == 8  # TX-011
    assert sum(gap.late_days for gap in gaps) == 63
    longest = max(gaps, key=lambda gap: gap.longest_wait)
    assert (longest.first_receipt, longest.run.payment, longest.longest_wait) == (
        date(2027, 7, 24),
        date(2027, 9, 20),
        58,
    )
    court = read_calendar(CALENDAR, payment_column="court_date").gaps
    assert sum(1 for gap in court if gap.late_days) == 6
    assert sum(gap.late_days for gap in court) == 39
    assert max(gap.longest_wait for gap in court) == 54
    courts = [date.fromisoformat(r["court_date"]) for r in records]
    assert not [day for day in courts if date(2027, 8, 5) < day < date(2027, 9, 16)]  # TX-012


# The command line.


def test_price_interest_writes_a_report_and_a_csv(tmp_path: Path, capsys) -> None:
    report, table = tmp_path / "interest.md", tmp_path / "interest.csv"
    code = main(["price", "--interest", str(MODEL), "--report", str(report), "--csv", str(table)])
    assert code == 1  # the model county carries four errors
    out = capsys.readouterr().out
    assert "Paid after the statutory period" in out and "Fiscal year 2027: 7.75%" in out
    assert "## Rates used" in report.read_text(encoding="utf-8")
    assert table.read_text(encoding="utf-8").startswith("# SYNTHETIC MODEL DATA")


def test_price_interest_options(tmp_path: Path, capsys) -> None:
    source = tmp_path / "clean.csv"
    source.write_text(
        "# profile: texas\n# export_date: 2026-12-31\n"
        "record_id,payer_unit,payee_id,amount,currency,invoice_date,received_date,paid_date\n"
        "A,Unit A,V-1,10000.00,USD,2026-06-01,2026-06-03,2026-07-13\n",
        encoding="utf-8",
    )
    assert main(["price", "--interest", str(source)]) == 0
    assert "23.29" in capsys.readouterr().out
    assert main(["price", "--interest", str(source), "--overdue-day", "46"]) == 0
    assert "Paid on time: 1" in capsys.readouterr().out
    assert main(["price", "--interest", str(ROOT / "examples" / "vendor-view.csv")]) == 2
    with pytest.raises(SystemExit):
        main(["price", "--fee", "3", "--days-earlier", "30", "--csv", str(tmp_path / "x.csv")])
    with pytest.raises(SystemExit):
        main(["price", "--terms", "2/10 net 30", "--report", str(tmp_path / "x.md")])


def test_calendar_command_writes_markdown_and_csv(tmp_path: Path, capsys) -> None:
    report, table = tmp_path / "calendar.md", tmp_path / "calendar.csv"
    code = main(["calendar", str(CALENDAR), "--report", str(report), "--csv", str(table)])
    assert code == 0
    assert "8 of 20 gaps" in capsys.readouterr().out
    assert "PUBLIC SOURCE EXTRACT" in report.read_text(encoding="utf-8")
    assert table.read_text(encoding="utf-8").count("\n2027-") == 20
    assert main(["calendar", str(CALENDAR), "--payment-column", "court_date"]) == 0
    assert main(["calendar", str(CALENDAR), "--payment-column", "missing"]) == 2


@pytest.mark.parametrize(
    "command",
    [
        ["price", "--interest", "{input}", "--report", "{input}"],
        ["price", "--interest", "{input}", "--csv", "{input}"],
        ["price", "--interest", "{input}", "--rates", "{other}", "--report", "{other}"],
        ["calendar", "{input}", "--report", "{input}"],
        ["calendar", "{input}", "--csv", "{input}"],
        ["check", "{input}", "--rates", "{other}", "--report", "{other}"],
    ],
)
def test_no_new_output_overwrites_an_input(tmp_path: Path, command: list[str]) -> None:
    source = tmp_path / "input.csv"
    source.write_bytes((CALENDAR if command[0] == "calendar" else MODEL).read_bytes())
    other = tmp_path / "rates.csv"
    other.write_text("fiscal_year,rate_percent,source\n2028,7.00,test\n", encoding="utf-8")
    before = source.read_bytes(), other.read_bytes()
    args = [part.format(input=source, other=other) for part in command]
    assert main(args) == 2
    assert (source.read_bytes(), other.read_bytes()) == before


def test_a_rates_file_that_cannot_be_read(tmp_path: Path) -> None:
    bad = tmp_path / "rates.csv"
    bad.write_text("fiscal_year,rate_percent,source\n28,7,test\n", encoding="utf-8")
    with pytest.raises(ValueError, match="four-digit fiscal year"):
        texas.read_rates(bad)
    bad.write_text("year,rate\n2028,7\n", encoding="utf-8")
    with pytest.raises(ValueError, match="needs the column"):
        texas.read_rates(bad)
