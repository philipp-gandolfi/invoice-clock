"""price: what a day of waiting costs, and what paying for speed really costs a year."""

from __future__ import annotations

import csv
import math
import re
from dataclasses import dataclass
from pathlib import Path

OFFER_COLUMNS = ("offer_id", "description", "fee_percent", "standard_days", "paid_after_days")
#: The same message as the browser calculator (docs/calc.js).
RANGE_ERROR = "The annualized result is outside the supported numeric range."

TERMS = re.compile(
    r"^\s*(?P<fee>\d+(?:\.\d+)?)\s*/\s*(?P<discount>\d+)\s*,?\s*(?:net|n)\s*/?\s*(?P<net>\d+)\s*$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class OfferCost:
    """The yearly cost of giving up a fee to be paid some days earlier."""

    fee: float
    days_earlier: float
    simple: float
    compound: float


@dataclass(frozen=True)
class WaitCost:
    """What an amount could have earned at a yearly rate while it waited."""

    amount: float
    annual_rate: float
    days: float
    simple: float
    compound: float


def early_payment_cost(fee: float, days_earlier: float) -> OfferCost:
    """Fee as a fraction (0.03 for 3 %), days earlier than the standard payment date.

    simple:   fee / (1 - fee) * 365 / days_earlier
    compound: (1 / (1 - fee)) ** (365 / days_earlier) - 1
    """
    if not (math.isfinite(fee) and 0 < fee < 1):
        raise ValueError("the fee must lie between 0 and 100 percent")
    if not (math.isfinite(days_earlier) and days_earlier > 0):
        raise ValueError("the payment must come a finite number of days earlier, more than zero")
    try:
        simple = fee / (1 - fee) * 365 / days_earlier
        compound = (1 / (1 - fee)) ** (365 / days_earlier) - 1
    except OverflowError as error:
        raise ValueError(RANGE_ERROR) from error
    if not (math.isfinite(simple) and math.isfinite(compound)):
        raise ValueError(RANGE_ERROR)
    return OfferCost(fee, days_earlier, simple, compound)


def offer_days(standard_days: float, paid_after_days: float) -> float:
    """Days saved by an offer; the early payment comes at day 0 or later, before the standard."""
    if not (
        math.isfinite(standard_days)
        and math.isfinite(paid_after_days)
        and 0 <= paid_after_days < standard_days
    ):
        raise ValueError(
            "the early payment must come 0 days or more after the invoice, "
            "and sooner than the standard payment"
        )
    return standard_days - paid_after_days


def parse_terms(text: str) -> tuple[float, int, int]:
    """Read early-payment terms such as '2/10 net 30': fee fraction, discount days, net days."""
    match = TERMS.match(text)
    if not match:
        raise ValueError(f"terms must look like '2/10 net 30', got {text!r}")
    fee = float(match.group("fee")) / 100
    discount, net = int(match.group("discount")), int(match.group("net"))
    if net <= discount:
        raise ValueError("the net days must be more than the discount days")
    return fee, discount, net


def terms_cost(text: str) -> OfferCost:
    fee, discount, net = parse_terms(text)
    return early_payment_cost(fee, net - discount)


def cost_of_waiting(amount: float, annual_rate: float, days: float) -> WaitCost:
    """simple: amount * rate * days / 365; compound: amount * ((1 + rate) ** (days / 365) - 1)."""
    for name, value in (("amount", amount), ("rate", annual_rate), ("days", days)):
        if not math.isfinite(value) or value < 0:
            raise ValueError(f"the {name} must be a finite number, not negative")
    try:
        simple = amount * annual_rate * days / 365
        compound = amount * ((1 + annual_rate) ** (days / 365) - 1)
    except OverflowError as error:
        raise ValueError(RANGE_ERROR) from error
    if not (math.isfinite(simple) and math.isfinite(compound)):
        raise ValueError(RANGE_ERROR)
    return WaitCost(amount, annual_rate, days, simple, compound)


def parse_percent(text: str) -> float:
    """'3' or '3%' -> 0.03. Values are always percent."""
    cleaned = text.strip().removesuffix("%").strip()
    try:
        value = float(cleaned)
    except ValueError as error:
        raise ValueError(f"not a percentage: {text!r}") from error
    if not math.isfinite(value):
        raise ValueError(f"not a finite percentage: {text!r}")
    return value / 100


@dataclass(frozen=True)
class Offer:
    offer_id: str
    description: str
    cost: OfferCost
    standard_days: int
    paid_after_days: int


@dataclass(frozen=True)
class OfferFile:
    """The offers in a file, and the comment lines above them (such as a model-data notice)."""

    offers: list[Offer]
    notes: list[str]


def read_offer_file(path: Path | str) -> OfferFile:
    """Read offers: offer_id, description, fee_percent, standard_days, paid_after_days.

    Comment lines start with '#' and are kept as notes for the report.
    """
    path = Path(path)
    text = path.read_text(encoding="utf-8-sig")
    notes = [line.lstrip("#").strip() for line in text.splitlines() if line.startswith("#")]
    lines = [line for line in text.splitlines() if line.strip() and not line.startswith("#")]
    reader = csv.DictReader(lines, strict=True)
    try:
        missing = [column for column in OFFER_COLUMNS if column not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(
                f"{path.name}: the offers file needs the column(s) {', '.join(missing)}"
            )
        offers: list[Offer] = []
        for number, record in enumerate(reader, start=1):
            try:
                standard, after = int(record["standard_days"]), int(record["paid_after_days"])
                cost = early_payment_cost(
                    parse_percent(record["fee_percent"]), offer_days(standard, after)
                )
            except (TypeError, ValueError) as error:
                raise ValueError(f"{path.name}, offer {number}: {error}") from error
            offers.append(Offer(record["offer_id"], record["description"], cost, standard, after))
    except csv.Error as error:
        raise ValueError(f"{path.name}: the CSV cannot be read ({error})") from error
    return OfferFile(offers, [note for note in notes if note])


def read_offers(path: Path | str) -> list[Offer]:
    """The offers of a file, without its notes."""
    return read_offer_file(path).offers
