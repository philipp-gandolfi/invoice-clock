import random
import time
from datetime import date, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from invoice_clock.check import check
from invoice_clock.contract import parse_export
from invoice_clock.measure import business_days, days_between, measure, percentile

HEADER = (
    "record_id,payer_unit,payee_id,amount,currency,invoice_date,received_date,approved_date,"
    "finance_received_date,paid_date"
)
META = "# profile: payer\n# export_date: 2024-07-15\n"


def stats_for(*rows: str, meta: str = META, header: str = HEADER, **options: object) -> dict:
    result = check(parse_export(meta + header + "\n" + "\n".join(rows) + "\n", source="t.csv"))
    found = measure(result, **options)  # type: ignore[arg-type]
    return {(item.segment.name, item.group): item for item in found}


def line(record: str, unit: str, *dates: str) -> str:
    return ",".join([record, unit, "V-1", "100.00", "USD", *dates])


@pytest.mark.parametrize(
    "start, end, expected",
    [
        (date(2024, 1, 5), date(2024, 1, 8), 1),  # Friday to Monday
        (date(2024, 1, 1), date(2024, 1, 5), 4),  # Monday to Friday
        (date(2024, 1, 3), date(2024, 1, 3), 0),
        (date(2024, 1, 8), date(2024, 1, 5), -1),
    ],
)
def test_business_days(start: date, end: date, expected: int) -> None:
    assert business_days(start, end) == expected


def test_business_days_leave_out_holidays() -> None:
    assert business_days(date(2024, 1, 1), date(2024, 1, 5), frozenset({date(2024, 1, 3)})) == 3


def test_percentile_uses_the_nearest_rank() -> None:
    assert percentile(list(range(1, 11)), 0.9) == 9
    assert percentile([5], 0.9) == 5
    assert percentile([3, 1, 2], 0.5) == 2


def test_each_stretch_is_measured_and_labeled() -> None:
    stats = stats_for(
        line("P-1", "Unit A", "2024-01-01", "2024-01-05", "2024-01-15", "2024-01-17", "2024-01-19"),
        line("P-2", "Unit A", "2024-02-01", "2024-02-03", "2024-02-28", "2024-03-01", "2024-03-04"),
    )
    total = stats[("total", None)]
    assert (total.n, total.excluded, total.median) == (2, 0, 22.0)
    assert stats[("finance", None)].median == 2.5
    assert stats[("vendor_wait", None)].p90 == 32
    assert total.within_30 == 1.0
    assert total.label == (
        "total: received_date -> paid_date, calendar days, n=2, no date=0, left out=0"
    )
    assert ("open_age", None) not in stats


def test_rows_with_an_error_are_left_out_and_counted() -> None:
    stats = stats_for(
        line("P-1", "Unit A", "2024-01-01", "2024-01-05", "2024-01-15", "2024-01-17", "2024-01-19"),
        line("P-2", "Unit A", "2024-02-01", "2024-02-03", "2024-03-02", "2024-03-01", "2024-03-04"),
    )
    assert (stats[("total", None)].n, stats[("total", None)].excluded) == (1, 1)


def test_a_missing_optional_date_removes_the_row_from_that_stretch_only() -> None:
    stats = stats_for(
        line("P-1", "Unit A", "2024-01-01", "2024-01-05", "", "2024-01-17", "2024-01-19"),
    )
    review = stats[("review", None)]
    assert (review.n, review.no_date, review.excluded) == (0, 1, 0)
    assert stats[("total", None)].n == 1


def test_business_days_change_the_numbers_not_the_rows() -> None:
    rows = [
        line("P-1", "Unit A", "2024-01-01", "2024-01-05", "2024-01-15", "2024-01-19", "2024-01-22")
    ]
    calendar = stats_for(*rows)[("finance", None)]
    business = stats_for(*rows, basis="business")[("finance", None)]
    assert (calendar.median, business.median) == (3, 1)


def test_unknown_basis_is_refused() -> None:
    with pytest.raises(ValueError):
        stats_for(basis="fortnights")


def test_groups_are_measured_next_to_the_whole() -> None:
    stats = stats_for(
        line("P-1", "Unit A", "2024-01-01", "2024-01-05", "2024-01-15", "2024-01-17", "2024-01-19"),
        line("P-2", "Unit B", "2024-02-01", "2024-02-03", "2024-02-28", "2024-03-01", "2024-03-04"),
        group_by="payer_unit",
    )
    assert stats[("total", "Unit A")].n == 1
    assert stats[("total", "Unit B")].n == 1
    assert stats[("total", None)].n == 2


def test_open_invoices_age_until_the_export_date() -> None:
    header = "record_id,payer_unit,payee_id,amount,currency,invoice_date,paid_date"
    meta = "# profile: vendor\n# export_date: 2024-07-15\n"
    stats = stats_for(
        "A-1,Unit C,Vendor A,10.00,USD,2024-06-15,",
        "A-2,Unit C,Vendor A,10.00,USD,2024-05-01,2024-06-01",
        meta=meta,
        header=header,
    )
    assert (stats[("open_age", None)].n, stats[("open_age", None)].median) == (1, 30)
    assert (stats[("vendor_wait", None)].n, stats[("vendor_wait", None)].median) == (1, 31)
    # Each stretch names its own denominator: paid invoices for vendor_wait, open ones for open_age.
    assert stats[("vendor_wait", None)].no_date == stats[("open_age", None)].no_date == 0


def test_open_invoices_without_an_export_date_count_as_no_date() -> None:
    header = "record_id,payer_unit,payee_id,amount,currency,invoice_date,paid_date"
    stats = stats_for(
        "A-1,Unit C,Vendor A,10.00,USD,2024-06-15,",
        "A-2,Unit C,Vendor A,10.00,USD,2024-05-01,2024-06-01",
        meta="# profile: vendor\n",
        header=header,
    )
    open_age = stats[("open_age", None)]
    assert (open_age.n, open_age.no_date, open_age.excluded) == (0, 1, 0)


dates_in_order = st.lists(st.integers(0, 90), min_size=4, max_size=4).map(
    lambda gaps: [date(2024, 1, 1) + timedelta(days=sum(gaps[:index])) for index in range(5)]
)


@given(dates_in_order, st.sampled_from(["calendar", "business"]))
def test_the_stretches_add_up(chain: list[date], basis: str) -> None:
    invoice, received, approved, finance, paid = chain

    def span(start: date, end: date) -> int:
        return days_between(start, end, basis)

    assert span(received, approved) + span(approved, finance) == span(received, finance)
    assert span(received, finance) + span(finance, paid) == span(received, paid)
    assert span(invoice, received) + span(received, paid) == span(invoice, paid)


@given(st.lists(dates_in_order, min_size=1, max_size=15), st.randoms(use_true_random=False))
def test_row_order_does_not_change_any_number(chains: list[list[date]], rng: random.Random) -> None:
    rows = [
        line(f"P-{index}", "Unit A", *(day.isoformat() for day in chain))
        for index, chain in enumerate(chains)
    ]
    shuffled = rows[:]
    rng.shuffle(shuffled)
    first, second = stats_for(*rows), stats_for(*shuffled)
    assert {key: (s.n, s.median, s.p90, s.within_30) for key, s in first.items()} == {
        key: (s.n, s.median, s.p90, s.within_30) for key, s in second.items()
    }


def naive_business_days(start: date, end: date, holidays: frozenset[date]) -> int:
    sign, (low, high) = (1, (start, end)) if start <= end else (-1, (end, start))
    count, day = 0, low
    while day < high:
        day += timedelta(days=1)
        if day.weekday() < 5 and day not in holidays:
            count += 1
    return sign * count


@given(
    st.dates(min_value=date(2020, 1, 1), max_value=date(2028, 12, 31)),
    st.integers(-400, 400),
    st.frozensets(st.dates(min_value=date(2019, 1, 1), max_value=date(2030, 1, 1)), max_size=6),
)
def test_business_days_match_a_day_by_day_count(start: date, offset: int, holidays) -> None:
    end = start + timedelta(days=offset)
    assert business_days(start, end, holidays) == naive_business_days(start, end, holidays)


def test_business_days_are_fast_over_long_spans() -> None:
    started = time.perf_counter()
    # 3,652,058 days: 521,722 full weeks of five weekdays, then Tuesday to Friday.
    assert business_days(date(1, 1, 1), date(9999, 12, 31)) == 521_722 * 5 + 4
    assert time.perf_counter() - started < 0.05
