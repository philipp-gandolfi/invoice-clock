"""Write the synthetic model files in examples/. Deterministic: same seed, same files.

Run from the repository root:  python scripts/make_model_data.py

Everything here is invented. The units are Unit A to Unit H, the vendors are V-0001 and
up, and the share of each defect is chosen to make the checks visible, not taken from any
real export.
"""

from __future__ import annotations

import csv
import io
import math
import random
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"
WINDOW = (date(2024, 1, 1), date(2024, 6, 30))
EXPORT_DATE = date(2024, 7, 15)
HEADER = [
    "record_id",
    "payer_unit",
    "payee_id",
    "payee_size",
    "amount",
    "currency",
    "service_date",
    "invoice_date",
    "received_date",
    "approved_date",
    "finance_received_date",
    "due_date",
    "paid_date",
]
#: Median days from complete invoice received to department approval, per unit.
REVIEW_MEDIAN = {
    "Unit A": 8,
    "Unit B": 12,
    "Unit C": 18,
    "Unit D": 26,
    "Unit E": 35,
    "Unit F": 15,
    "Unit G": 50,
    "Unit H": 10,
}
ROWS = 2000
CONTRACT_DAYS = 60


def lognormal_days(rng: random.Random, median: float, sigma: float, low: int, high: int) -> int:
    value = round(math.exp(rng.gauss(math.log(median), sigma)))
    return max(low, min(high, value))


def weekdays_back(day: date, count: int) -> date:
    while count > 0:
        day -= timedelta(days=1)
        if day.weekday() < 5:
            count -= 1
    return day


def random_weekday(rng: random.Random, start: date, end: date) -> date:
    while True:
        day = start + timedelta(days=rng.randrange((end - start).days + 1))
        if day.weekday() < 5:
            return day


def model_city() -> list[dict[str, str]]:
    rng = random.Random(20240715)
    units = list(REVIEW_MEDIAN)
    rows: list[dict[str, str]] = []
    for index in range(1, ROWS + 1):
        unit = rng.choices(units, weights=[16, 14, 14, 12, 10, 12, 10, 12])[0]
        paid = random_weekday(rng, *WINDOW)
        finance = rng.choices([1, 2, 3, 4, 5, 6], weights=[20, 38, 18, 10, 8, 6])[0]
        finance_received = weekdays_back(paid, finance)
        handoff = lognormal_days(rng, 4, 0.6, 0, 30)
        approved = finance_received - timedelta(days=handoff)
        review = lognormal_days(rng, REVIEW_MEDIAN[unit], 0.8, 0, 200)
        received = approved - timedelta(days=review)
        intake = lognormal_days(rng, 8, 0.7, 0, 60)
        invoice = received - timedelta(days=intake)
        service = invoice - timedelta(days=rng.randrange(0, 21))
        amount = max(50.0, round(math.exp(rng.gauss(math.log(12000), 1.0)), 2))
        size = rng.choices(["small", "mwdbe", "other"], weights=[45, 25, 30])[0]
        rows.append(
            {
                "record_id": f"P-2024-{index:05d}",
                "payer_unit": unit,
                "payee_id": f"V-{rng.randrange(1, 421):04d}",
                "payee_size": size,
                "amount": f"{amount:.2f}",
                "currency": "USD",
                "service_date": service.isoformat(),
                "invoice_date": invoice.isoformat(),
                "received_date": received.isoformat(),
                "approved_date": approved.isoformat(),
                "finance_received_date": finance_received.isoformat(),
                "due_date": (invoice + timedelta(days=CONTRACT_DAYS)).isoformat(),
                "paid_date": paid.isoformat(),
            }
        )
    inject_defects(rng, rows)
    return rows


def inject_defects(rng: random.Random, rows: list[dict[str, str]]) -> None:
    """Illustrative defects of the kinds the Chicago audit describes."""
    pool = list(range(len(rows)))
    rng.shuffle(pool)
    take = iter(pool)

    for _ in range(20):  # dates out of order: approval typed after receipt in finance
        row = rows[next(take)]
        finance = date.fromisoformat(row["finance_received_date"])
        row["approved_date"] = (finance + timedelta(days=rng.randrange(2, 12))).isoformat()
    for _ in range(10):  # paid after the reporting window, before the export
        row = rows[next(take)]
        row["paid_date"] = date(2024, 7, rng.randrange(1, 13)).isoformat()
    for _ in range(10):  # a required date left blank
        rows[next(take)]["finance_received_date"] = ""
    for _ in range(4):  # a typo in the year of payment
        row = rows[next(take)]
        row["paid_date"] = row["paid_date"].replace("2024", "2042", 1)
    for _ in range(3):  # a date in US format
        row = rows[next(take)]
        received = date.fromisoformat(row["received_date"])
        row["received_date"] = received.strftime("%m/%d/%Y")
    for _ in range(2):  # zero or negative amount
        rows[next(take)]["amount"] = rng.choice(["0.00", "-125.00"])
    for _ in range(2):  # a record ID that appears twice
        target, source = rows[next(take)], rows[next(take)]
        target["record_id"] = source["record_id"]
    # Unit F types the receipt date into the invoice date on most rows.
    for row in rows:
        if row["payer_unit"] == "Unit F" and rng.random() < 0.7 and "/" not in row["received_date"]:
            row["invoice_date"] = row["received_date"]


def vendor_view() -> list[dict[str, str]]:
    """One fictional small contractor's own invoices to two units, paid and open."""
    rng = random.Random(42)
    rows: list[dict[str, str]] = []
    day = date(2024, 1, 8)
    for index in range(1, 25):
        unit = "Unit C" if index % 3 else "Unit G"
        invoice = day + timedelta(days=rng.randrange(0, 4))
        day += timedelta(days=7)
        wait = lognormal_days(rng, 45 if unit == "Unit C" else 80, 0.45, 12, 170)
        paid = invoice + timedelta(days=wait)
        rows.append(
            {
                "record_id": f"A-{index:03d}",
                "payer_unit": unit,
                "payee_id": "Vendor A",
                "payee_size": "small",
                "amount": f"{round(rng.uniform(2500, 18000), 2):.2f}",
                "currency": "USD",
                "invoice_date": invoice.isoformat(),
                "due_date": (invoice + timedelta(days=CONTRACT_DAYS)).isoformat(),
                "paid_date": paid.isoformat() if paid <= EXPORT_DATE else "",
            }
        )
    return rows


def carrier_offers() -> list[dict[str, str]]:
    return [
        {
            "offer_id": "Q1",
            "description": "Broker 1 quick pay",
            "fee_percent": "3",
            "standard_days": "35",
            "paid_after_days": "2",
        },
        {
            "offer_id": "Q2",
            "description": "Broker 2 quick pay",
            "fee_percent": "2",
            "standard_days": "35",
            "paid_after_days": "2",
        },
        {
            "offer_id": "Q3",
            "description": "Broker 3 quick pay",
            "fee_percent": "5",
            "standard_days": "45",
            "paid_after_days": "5",
        },
        {
            "offer_id": "F1",
            "description": "Factoring, flat fee",
            "fee_percent": "2.5",
            "standard_days": "35",
            "paid_after_days": "1",
        },
        {
            "offer_id": "T1",
            "description": "Early-payment discount 2/10 net 30",
            "fee_percent": "2",
            "standard_days": "30",
            "paid_after_days": "10",
        },
    ]


def render(comments: list[str], header: list[str], rows: list[dict[str, str]]) -> str:
    buffer = io.StringIO()
    for comment in comments:
        buffer.write(f"# {comment}\n")
    writer = csv.DictWriter(buffer, fieldnames=header, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def render_files() -> dict[str, str]:
    """File name in examples/ -> exact text."""
    synthetic = "SYNTHETIC MODEL DATA. No real records."
    window = f"window: {WINDOW[0]}..{WINDOW[1]}"
    return {
        "model-city-2024h1.csv": render(
            [
                synthetic,
                "A fictional city's payment export, first half of 2024. Units, vendors and amounts "
                "are invented; the defects are illustrative.",
                "profile: payer",
                f"export_date: {EXPORT_DATE}",
                window,
            ],
            HEADER,
            model_city(),
        ),
        "vendor-view.csv": render(
            [
                synthetic,
                "One fictional small contractor's own invoices to two units, paid and open.",
                "profile: vendor",
                f"export_date: {EXPORT_DATE}",
                window,
            ],
            [
                "record_id",
                "payer_unit",
                "payee_id",
                "payee_size",
                "amount",
                "currency",
                "invoice_date",
                "due_date",
                "paid_date",
            ],
            vendor_view(),
        ),
        "carrier-offers.csv": render(
            [
                synthetic,
                "Fictional offers to a trucking carrier: quick pay, factoring and an early-payment "
                "discount.",
            ],
            ["offer_id", "description", "fee_percent", "standard_days", "paid_after_days"],
            carrier_offers(),
        ),
    }


def main() -> None:
    for name, text in render_files().items():
        (EXAMPLES / name).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
