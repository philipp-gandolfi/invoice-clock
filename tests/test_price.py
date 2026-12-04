import json
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from invoice_clock.price import (
    RANGE_ERROR,
    cost_of_waiting,
    early_payment_cost,
    offer_days,
    parse_percent,
    parse_terms,
    read_offer_file,
    read_offers,
    terms_cost,
)

ROOT = Path(__file__).resolve().parent.parent
REFERENCE = json.loads(
    (ROOT / "tests" / "fixtures" / "price_reference.json").read_text(encoding="utf-8")
)
RATE = REFERENCE["rate_tolerance"]
MONEY = REFERENCE["money_tolerance"]

fees = st.floats(min_value=0.001, max_value=0.2, allow_nan=False)
days = st.floats(min_value=1, max_value=365, allow_nan=False)


@pytest.mark.parametrize("case", REFERENCE["early_payment"], ids=lambda case: case["label"])
def test_early_payment_matches_the_shared_reference(case: dict) -> None:
    cost = early_payment_cost(case["fee"], case["days_earlier"])
    assert abs(cost.simple - case["simple"]) < RATE
    assert abs(cost.compound - case["compound"]) < RATE


@pytest.mark.parametrize("case", REFERENCE["terms"], ids=lambda case: case["terms"])
def test_terms_match_the_shared_reference(case: dict) -> None:
    assert parse_terms(case["terms"]) == (case["fee"], case["discount_days"], case["net_days"])
    cost = terms_cost(case["terms"])
    assert abs(cost.simple - case["simple"]) < RATE
    assert abs(cost.compound - case["compound"]) < RATE


@pytest.mark.parametrize("case", REFERENCE["waiting"], ids=lambda case: case["label"])
def test_waiting_matches_the_shared_reference(case: dict) -> None:
    cost = cost_of_waiting(case["amount"], case["rate"], case["days"])
    assert abs(cost.compound - case["compound"]) < MONEY


@pytest.mark.parametrize(
    "text", ["2/10 net 30", "2/10, net 30", "2/10 n/30", "2 / 10 NET 30", "2/10net30"]
)
def test_terms_are_read_in_common_spellings(text: str) -> None:
    assert parse_terms(text) == (0.02, 10, 30)


@pytest.mark.parametrize("text", ["2/30 net 10", "net 30", "", "2/10 net", "two/10 net 30"])
def test_terms_that_make_no_sense_are_refused(text: str) -> None:
    with pytest.raises(ValueError):
        parse_terms(text)


@pytest.mark.parametrize("fee, earlier", [(0, 10), (1, 10), (-0.1, 10), (0.03, 0), (0.03, -5)])
def test_impossible_offers_are_refused(fee: float, earlier: float) -> None:
    with pytest.raises(ValueError):
        early_payment_cost(fee, earlier)


@pytest.mark.parametrize(
    "amount, rate, waited", [(-1, 0.04, 10), (100, -0.01, 10), (100, 0.04, -1)]
)
def test_negative_waiting_inputs_are_refused(amount: float, rate: float, waited: float) -> None:
    with pytest.raises(ValueError):
        cost_of_waiting(amount, rate, waited)


@pytest.mark.parametrize(
    "text, value", [("3", 0.03), ("3%", 0.03), (" 4.05 % ", 0.0405), ("0", 0.0)]
)
def test_percent_is_read_as_percent(text: str, value: float) -> None:
    assert parse_percent(text) == pytest.approx(value)


def test_a_percentage_that_is_not_a_number_is_refused() -> None:
    with pytest.raises(ValueError):
        parse_percent("three")


@given(fee=fees, earlier=days, extra=st.floats(min_value=0.0001, max_value=0.05))
def test_cost_rises_with_the_fee(fee: float, earlier: float, extra: float) -> None:
    low, high = early_payment_cost(fee, earlier), early_payment_cost(fee + extra, earlier)
    assert high.simple > low.simple
    assert high.compound > low.compound


@given(fee=fees, earlier=days, extra=st.floats(min_value=0.5, max_value=100))
def test_cost_falls_when_the_payment_comes_earlier_by_more_days(
    fee: float, earlier: float, extra: float
) -> None:
    near, far = early_payment_cost(fee, earlier), early_payment_cost(fee, earlier + extra)
    assert far.simple < near.simple
    assert far.compound < near.compound


@given(fee=fees, earlier=days)
def test_compounding_never_lowers_the_cost_within_a_year(fee: float, earlier: float) -> None:
    cost = early_payment_cost(fee, earlier)
    assert cost.compound >= cost.simple - 1e-12


@given(
    amount=st.floats(min_value=0, max_value=1e9),
    rate=st.floats(min_value=0, max_value=0.5),
    waited=st.floats(min_value=0, max_value=3650),
)
def test_waiting_costs_scale_with_the_amount(amount: float, rate: float, waited: float) -> None:
    single, double = (
        cost_of_waiting(amount, rate, waited),
        cost_of_waiting(2 * amount, rate, waited),
    )
    assert double.simple == pytest.approx(2 * single.simple, rel=1e-9, abs=1e-9)
    assert double.compound == pytest.approx(2 * single.compound, rel=1e-9, abs=1e-9)
    assert cost_of_waiting(amount, rate, 0).compound == 0


def test_the_example_offers_are_priced() -> None:
    offers = {
        offer.offer_id: offer for offer in read_offers(ROOT / "examples" / "carrier-offers.csv")
    }
    assert set(offers) == {"Q1", "Q2", "Q3", "F1", "T1"}
    assert offers["Q1"].cost.days_earlier == 33
    assert abs(offers["Q1"].cost.simple - 0.342) < RATE
    assert abs(offers["T1"].cost.compound - 0.446) < RATE


@pytest.mark.parametrize("text", ["nan", "inf", "-inf"])
def test_percentages_that_are_not_finite_are_refused(text: str) -> None:
    with pytest.raises(ValueError):
        parse_percent(text)


def test_an_offer_paid_after_infinitely_many_days_is_refused() -> None:
    with pytest.raises(ValueError):
        early_payment_cost(0.03, float("inf"))


def test_an_offers_file_without_a_column_names_the_column(tmp_path: Path) -> None:
    path = tmp_path / "offers.csv"
    path.write_text("offer_id,description,fee_percent\nQ1,Quick pay,3\n", encoding="utf-8")
    with pytest.raises(ValueError, match="standard_days, paid_after_days"):
        read_offers(path)


def test_an_offer_with_a_broken_number_names_the_offer(tmp_path: Path) -> None:
    path = tmp_path / "offers.csv"
    path.write_text(
        "offer_id,description,fee_percent,standard_days,paid_after_days\nQ1,Quick pay,3,35,soon\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="offer 1"):
        read_offers(path)


def test_results_outside_the_numeric_range_give_the_shared_message() -> None:
    assert REFERENCE["range_error"] == RANGE_ERROR
    for case in REFERENCE["out_of_range"]:
        with pytest.raises(ValueError, match="outside the supported numeric range"):
            early_payment_cost(case["fee"], case["days_earlier"])
    with pytest.raises(ValueError, match="outside the supported numeric range"):
        cost_of_waiting(1, 1e6, 1e6)


@pytest.mark.parametrize("case", REFERENCE["offer_days_refused"], ids=lambda case: case["label"])
def test_an_early_payment_comes_before_the_standard_day_and_not_before_day_0(case: dict) -> None:
    with pytest.raises(ValueError, match="0 days or more"):
        offer_days(case["standard_days"], case["paid_after_days"])


def test_offer_days_are_the_days_saved() -> None:
    assert (offer_days(35, 2), offer_days(35, 0)) == (33, 35)


def test_an_offers_file_refuses_a_payment_before_the_invoice(tmp_path: Path) -> None:
    path = tmp_path / "offers.csv"
    path.write_text(
        "offer_id,description,fee_percent,standard_days,paid_after_days\nX1,Odd,3,30,-2\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="offer 1: the early payment must come 0 days or more"):
        read_offers(path)


def test_an_offers_file_keeps_its_notes() -> None:
    offer_file = read_offer_file(ROOT / "examples" / "carrier-offers.csv")
    assert offer_file.notes[0] == "SYNTHETIC MODEL DATA. No real records."
    assert len(offer_file.offers) == 5
