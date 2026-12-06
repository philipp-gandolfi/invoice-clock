"""Write the example reports in examples/reports/ from the example files.

Run from the repository root:  python scripts/build_reports.py
tests/test_examples.py fails when a committed report differs from what this script writes.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from invoice_clock import report  # noqa: E402
from invoice_clock.aging import aging, aging_csv, aging_markdown  # noqa: E402
from invoice_clock.check import check  # noqa: E402
from invoice_clock.contract import read_export  # noqa: E402
from invoice_clock.interest import statutory_interest  # noqa: E402
from invoice_clock.measure import measure  # noqa: E402
from invoice_clock.price import read_offer_file  # noqa: E402
from invoice_clock.schedule import read_calendar  # noqa: E402

EXAMPLES = ROOT / "examples"
REPORTS = EXAMPLES / "reports"
#: Illustrative reference rate: 3-month Treasury bill, October 2026 average, on a discount
#: basis (FRED series TB3MS). Shown for comparison only.
REFERENCE_RATE = 0.0405


def render_all() -> dict[str, str]:
    """Report file name -> exact text."""
    city = check(read_export(EXAMPLES / "model-city-2024h1.csv"))
    vendor = check(read_export(EXAMPLES / "vendor-view.csv"))
    offers = read_offer_file(EXAMPLES / "carrier-offers.csv")
    pass_through = check(read_export(EXAMPLES / "pass-through-la-synthetic.csv"))
    snapshot = aging(pass_through, date(2026, 3, 4))
    county = check(read_export(EXAMPLES / "texas-model-county-synthetic.csv"))
    priced = statutory_interest(county)
    calendar = EXAMPLES / "public" / "harris-county-payment-calendar-2027.csv"
    settlement = read_calendar(calendar)
    court = read_calendar(calendar, payment_column="court_date")
    return {
        "check-model-city.md": report.check_markdown(city),
        "measure-model-city.md": report.measure_markdown(measure(city), city, "calendar"),
        "measure-model-city-business-days.md": report.measure_markdown(
            measure(city, basis="business"), city, "business"
        ),
        "measure-model-city-by-unit.md": report.measure_markdown(
            measure(city, group_by="payer_unit"), city, "calendar"
        ),
        "check-vendor-view.md": report.check_markdown(vendor),
        "measure-vendor-view.md": report.measure_markdown(measure(vendor), vendor, "calendar"),
        "price-carrier-offers.md": report.offers_markdown(
            offers.offers, "carrier-offers.csv", REFERENCE_RATE, offers.notes
        ),
        "check-vendor-view.json": json.dumps(report.check_json(vendor), indent=2) + "\n",
        "check-pass-through-la.md": report.check_markdown(pass_through),
        "measure-pass-through-la.md": report.measure_markdown(
            measure(pass_through), pass_through, "calendar"
        ),
        "aging-pass-through-la.md": aging_markdown(snapshot),
        "aging-pass-through-la.csv": aging_csv(snapshot),
        "aging-contracts-pass-through-la.csv": aging_csv(snapshot, summary=True),
        "check-texas-model-county.md": report.check_markdown(county),
        "measure-texas-model-county.md": report.measure_markdown(
            measure(county), county, "calendar"
        ),
        "interest-texas-model-county.md": report.interest_markdown(priced),
        "interest-texas-model-county.csv": report.interest_csv(priced),
        "calendar-harris-county-2027.md": report.calendar_markdown(settlement),
        "calendar-harris-county-2027-court-dates.md": report.calendar_markdown(court),
    }


def main() -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    for name, text in render_all().items():
        (REPORTS / name).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
