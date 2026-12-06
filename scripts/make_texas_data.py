"""Write the synthetic Texas model file in examples/. Deterministic: same seed, same file.

Run from the repository root:  python scripts/make_texas_data.py

Everything here is invented: a fictional Texas county with six units (Unit A to Unit F) that
pays approved invoices in a weekly payment run. The share of invoices paid after the statutory
period is chosen to sit near the one invoice in seven that Harris County reported for 2024; the
dates, amounts, vendors and defects are not taken from any record.
"""

from __future__ import annotations

import csv
import io
import math
import random
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"
NAME = "texas-model-county-synthetic.csv"
SEED = 2251
ROWS = 600
EXPORT_DATE = date(2026, 11, 30)
WINDOW = (date(2026, 6, 1), date(2026, 11, 30))
FIRST_RECEIPT = date(2026, 6, 1)
LAST_RECEIPT = date(2026, 10, 30)
HEADER = [
    "record_id",
    "payer_unit",
    "payee_id",
    "payee_size",
    "amount",
    "currency",
    "goods_received_date",
    "service_completed_date",
    "invoice_date",
    "received_date",
    "approved_date",
    "finance_received_date",
    "paid_date",
    "dispute_notice_date",
    "interest_paid",
]
#: Median days from the clock's start to the unit's approval.
REVIEW_MEDIAN = {
    "Unit A": 5,
    "Unit B": 7,
    "Unit C": 9,
    "Unit D": 11,
    "Unit E": 14,
    "Unit F": 19,
}
#: Days before a payment run by which the finance office must hold the approved invoice.
RUN_CUTOFF_DAYS = 5
#: Rates by fiscal year, as the Texas Comptroller published them (see src/invoice_clock/texas.py).
RATES = {2026: Decimal("8.50"), 2027: Decimal("7.75")}


def lognormal_days(rng: random.Random, median: float, sigma: float, low: int, high: int) -> int:
    value = round(math.exp(rng.gauss(math.log(median), sigma)))
    return max(low, min(high, value))


def random_weekday(rng: random.Random, start: date, end: date) -> date:
    while True:
        day = start + timedelta(days=rng.randrange((end - start).days + 1))
        if day.weekday() < 5:
            return day


def next_run(day: date) -> date:
    """The first Thursday that is at least RUN_CUTOFF_DAYS after the day."""
    run = day + timedelta(days=RUN_CUTOFF_DAYS)
    while run.weekday() != 3:
        run += timedelta(days=1)
    return run


def fiscal_year(day: date) -> int:
    return day.year + 1 if day.month >= 9 else day.year


def interest(amount: Decimal, start: date, paid: date, extra_day: bool = False) -> Decimal:
    last_on_time = start + timedelta(days=30)
    late = (paid - last_on_time).days + (1 if extra_day else 0)
    rate = RATES[fiscal_year(last_on_time + timedelta(days=1))]
    raw = amount * rate / Decimal(100) * Decimal(late) / Decimal(365)
    return raw.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def model_county() -> list[dict[str, str]]:
    rng = random.Random(SEED)
    rows: list[dict[str, str]] = []
    for number in range(1, ROWS + 1):
        unit = f"Unit {'ABCDEF'[rng.randrange(6)]}"
        received = random_weekday(rng, FIRST_RECEIPT, LAST_RECEIPT)
        invoice = received - timedelta(days=lognormal_days(rng, 3, 0.6, 0, 20))
        kind = rng.random()
        event: date | None = None
        if kind < 0.80:
            if rng.random() < 0.2:
                event = received + timedelta(days=rng.randint(1, 12))
            else:
                event = received - timedelta(days=rng.randint(0, 30))
        start = max(received, event) if event else received
        approved = start + timedelta(days=lognormal_days(rng, REVIEW_MEDIAN[unit], 0.6, 1, 150))
        finance = approved + timedelta(days=lognormal_days(rng, 2, 0.5, 0, 10))
        paid = next_run(finance)
        disputed = rng.random() < 0.03
        notice: date | None = None
        if disputed:
            notice = received + timedelta(days=rng.randint(2, 18))
            paid = next_run(paid + timedelta(days=rng.randint(15, 45)))
        amount = Decimal(str(round(math.exp(rng.gauss(math.log(4800), 1.25)), 2))).quantize(
            Decimal("0.01")
        )
        amount = max(Decimal("50.00"), min(Decimal("750000.00"), amount))
        row = {
            "record_id": f"TX-2026-{number:05d}",
            "payer_unit": unit,
            "payee_id": f"V-{rng.randint(1, 180):04d}",
            "payee_size": rng.choice(["small", "small", "mwdbe", "other", "other"]),
            "amount": f"{amount:.2f}",
            "currency": "USD",
            "goods_received_date": str(event) if event and kind < 0.45 else "",
            "service_completed_date": str(event) if event and kind >= 0.45 else "",
            "invoice_date": str(invoice),
            "received_date": str(received),
            "approved_date": str(approved) if approved <= EXPORT_DATE else "",
            "finance_received_date": str(finance) if finance <= EXPORT_DATE else "",
            "paid_date": str(paid) if paid <= EXPORT_DATE else "",
            "dispute_notice_date": str(notice) if notice else "",
            "interest_paid": "",
        }
        if row["paid_date"] and not notice:
            late = (paid - (start + timedelta(days=30))).days
            draw = rng.random()
            if late > 0 and draw < 0.75:
                row["interest_paid"] = f"{interest(amount, start, paid):.2f}"
            elif late > 0 and draw < 0.90:
                row["interest_paid"] = f"{interest(amount, start, paid, extra_day=True):.2f}"
            elif late <= 0 and draw < 0.30:
                row["interest_paid"] = "0.00"
        rows.append(row)
    inject_defects(rows)
    return rows


def inject_defects(rows: list[dict[str, str]]) -> None:
    """A few defects of the kinds the rules look for, on fixed rows."""
    # IC-020: a dispute notice dated before the invoice was received.
    row = rows[36]
    received = date.fromisoformat(row["received_date"])
    row["dispute_notice_date"] = str(received - timedelta(days=4))
    row["interest_paid"] = ""
    # IC-026: a dispute notice 25 days after receipt.
    row = rows[60]
    received = date.fromisoformat(row["received_date"])
    row["dispute_notice_date"] = str(received + timedelta(days=25))
    row["interest_paid"] = ""
    # IC-021: a payment dated before the goods were received.
    row = rows[87]
    if row["paid_date"]:
        paid = date.fromisoformat(row["paid_date"])
        row["goods_received_date"] = str(paid + timedelta(days=3))
        row["service_completed_date"] = ""
        row["interest_paid"] = ""
    # IC-001: a receipt date written in US format.
    row = rows[149]
    received = date.fromisoformat(row["received_date"])
    row["received_date"] = received.strftime("%m/%d/%Y")
    row["interest_paid"] = ""
    # IC-007: one invoice exported twice.
    rows[210]["record_id"] = rows[209]["record_id"]


def render(rows: list[dict[str, str]]) -> str:
    stream = io.StringIO()
    for line in (
        "SYNTHETIC MODEL DATA. No real records.",
        "profile: texas",
        f"export_date: {EXPORT_DATE}",
        f"window: {WINDOW[0]}..{WINDOW[1]}",
        "A fictional Texas county that pays approved invoices in a weekly run.",
        "Dates, amounts, vendors and defects are invented; see scripts/make_texas_data.py.",
    ):
        stream.write(f"# {line}\n")
    writer = csv.DictWriter(stream, fieldnames=HEADER, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def render_files() -> dict[str, str]:
    return {NAME: render(model_county())}


def main() -> None:
    for name, text in render_files().items():
        (EXAMPLES / name).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
