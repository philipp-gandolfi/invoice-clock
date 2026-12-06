"""Command line: invoice-clock check | measure | aging | price | calendar | contract."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from invoice_clock import __version__, report, texas
from invoice_clock.aging import START_FIELDS, aging, aging_csv, aging_markdown
from invoice_clock.check import ALL_RULES, check
from invoice_clock.contract import (
    CHAIN,
    CONTRACT_VERSION,
    FIELDS,
    PROFILES,
    ContractError,
    Export,
    parse_date,
    read_export,
)
from invoice_clock.interest import statutory_interest
from invoice_clock.measure import measure
from invoice_clock.price import (
    cost_of_waiting,
    early_payment_cost,
    parse_percent,
    read_offer_file,
    terms_cost,
)
from invoice_clock.schedule import read_calendar


def _iso(text: str) -> date:
    parsed = parse_date(text)
    if parsed is None:
        raise argparse.ArgumentTypeError(f"not an ISO date (YYYY-MM-DD): {text!r}")
    return parsed


def _percent(text: str) -> float:
    try:
        return parse_percent(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def _file_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("file", type=Path, help="CSV export to read")
    parser.add_argument("--profile", choices=sorted(PROFILES), help="override the file's profile")
    parser.add_argument("--export-date", type=_iso, help="override the file's export date")
    parser.add_argument(
        "--window",
        nargs=2,
        metavar=("START", "END"),
        type=_iso,
        help="override the file's reporting window",
    )
    parser.add_argument("--report", type=Path, help="also write a Markdown report to this file")
    parser.add_argument("--json", type=Path, help="also write the result as JSON to this file")


def _texas_options(parser: argparse.ArgumentParser, default: int | None = 31) -> None:
    parser.add_argument(
        "--overdue-day",
        type=int,
        choices=texas.OVERDUE_DAYS,
        default=default,
        help="texas: overdue on day 31, or 46 for a governing body that meets monthly or less",
    )
    parser.add_argument(
        "--rates",
        type=Path,
        help="texas: CSV with fiscal_year, rate_percent and source, added to the built-in rates",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="invoice-clock",
        description="Measure how long money waits between invoice and payment.",
    )
    parser.add_argument("--version", action="version", version=f"invoice-clock {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    checker = sub.add_parser("check", help="test every row against the contract (exit 1 on errors)")
    _file_options(checker)
    checker.add_argument(
        "--misuse-threshold",
        type=float,
        default=0.5,
        help="IC-005: share of a unit's rows with invoice_date = received_date",
    )
    checker.add_argument(
        "--misuse-min-rows",
        type=int,
        default=20,
        help="IC-005: only units with at least this many rows",
    )
    _texas_options(checker)

    measurer = sub.add_parser("measure", help="days for each stretch of the clock, each labeled")
    _file_options(measurer)
    measurer.add_argument("--days", choices=("calendar", "business"), default="calendar")
    measurer.add_argument(
        "--holidays", type=Path, help="file with one ISO date per line, left out of business days"
    )
    measurer.add_argument(
        "--by", choices=("payer_unit", "payee_size"), help="also measure each group"
    )

    ager = sub.add_parser("aging", help="open invoices as of a dated cutoff, by contract")
    _file_options(ager)
    ager.add_argument("--as-of", type=_iso, required=True, help="close-of-day snapshot date")
    ager.add_argument("--by", choices=("contract",), default="contract")
    ager.add_argument("--start-field", choices=START_FIELDS, default="submitted_date")
    ager.add_argument("--csv", type=Path, help="invoice details in CSV")
    ager.add_argument("--summary-csv", type=Path, help="contract and currency totals in CSV")

    pricer = sub.add_parser("price", help="what waiting costs, and what paying for speed costs")
    what = pricer.add_mutually_exclusive_group(required=True)
    what.add_argument("--fee", type=_percent, help="fee in percent, for example 3 or 3%%")
    what.add_argument("--terms", help="early-payment terms such as '2/10 net 30'")
    what.add_argument("--amount", type=float, help="amount that waits")
    what.add_argument("--offers", type=Path, help="CSV file of offers to compare")
    what.add_argument(
        "--interest", type=Path, help="texas export: statutory interest per invoice and in total"
    )
    pricer.add_argument("--days-earlier", type=float, help="with --fee: days paid earlier")
    pricer.add_argument("--days", type=float, help="with --amount: days of waiting")
    pricer.add_argument(
        "--rate", type=_percent, help="yearly reference rate in percent, shown for comparison"
    )
    pricer.add_argument(
        "--report", type=Path, help="with --offers or --interest: write a Markdown report"
    )
    pricer.add_argument("--csv", type=Path, help="with --interest: late invoices in CSV")
    pricer.add_argument("--as-of", type=_iso, help="with --interest: age open invoices to this day")
    _texas_options(pricer, default=None)

    calendar = sub.add_parser(
        "calendar", help="the wait a published payment calendar sets by itself"
    )
    calendar.add_argument("file", type=Path, help="CSV calendar: one payment run per row")
    calendar.add_argument(
        "--overdue-day", type=int, choices=texas.OVERDUE_DAYS, default=31, help="31 or 46"
    )
    calendar.add_argument(
        "--cutoff-column", default="cutoff_date", help="last receipt day a run takes"
    )
    calendar.add_argument("--payment-column", default="payment_date", help="the day a run pays")
    calendar.add_argument("--report", type=Path, help="also write a Markdown report")
    calendar.add_argument("--csv", type=Path, help="also write the gaps between runs in CSV")

    sub.add_parser("contract", help="print the data contract in short")
    return parser


INPUT_OPTIONS = ("file", "holidays", "offers", "interest", "rates")
OUTPUT_OPTIONS = ("report", "json", "csv", "summary_csv")


def same_file(first: Path, second: Path) -> bool:
    """True when two paths name one file: the same path, a symlink or a hard link."""
    try:
        if first.resolve() == second.resolve():
            return True
        return first.exists() and second.exists() and first.samefile(second)
    except OSError:
        return False


def guard_outputs(args: argparse.Namespace) -> None:
    """Refuse, before anything is written, an output that names an input or another output."""
    inputs = [path for name in INPUT_OPTIONS if (path := getattr(args, name, None))]
    outputs = [path for name in OUTPUT_OPTIONS if (path := getattr(args, name, None))]
    for index, output in enumerate(outputs):
        clashes = [*inputs, *outputs[index + 1 :]]
        if any(same_file(output, other) for other in clashes):
            raise ValueError("output paths must be distinct and different from every input file")


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        guard_outputs(args)
        if args.command == "check":
            return _check(args)
        if args.command == "measure":
            return _measure(args)
        if args.command == "aging":
            return _aging(args)
        if args.command == "price":
            return _price(parser, args)
        if args.command == "calendar":
            return _calendar(args)
        return _contract()
    except (ContractError, ValueError, OSError) as error:
        print(f"invoice-clock: {error}", file=sys.stderr)
        return 2


def _read(args: argparse.Namespace) -> Export:
    window: tuple[date, date] | None = (args.window[0], args.window[1]) if args.window else None
    return read_export(args.file, profile=args.profile, export_date=args.export_date, window=window)


def _rates(args: argparse.Namespace) -> dict[int, texas.Rate] | None:
    return texas.read_rates(args.rates) if args.rates else None


def _check(args: argparse.Namespace) -> int:
    result = check(
        _read(args),
        misuse_threshold=args.misuse_threshold,
        misuse_min_rows=args.misuse_min_rows,
        overdue_day=args.overdue_day,
        rates=_rates(args),
    )
    print(report.check_text(result))
    if args.report:
        args.report.write_text(report.check_markdown(result), encoding="utf-8")
    if args.json:
        args.json.write_text(
            json.dumps(report.check_json(result), indent=2) + "\n", encoding="utf-8"
        )
    return 0 if result.passed else 1


def _measure(args: argparse.Namespace) -> int:
    holidays: frozenset[date] = frozenset()
    if args.holidays:
        found = []
        for line in args.holidays.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                parsed = parse_date(line)
                if parsed is None:
                    raise ValueError(f"{args.holidays}: not an ISO date: {line!r}")
                found.append(parsed)
        holidays = frozenset(found)
    result = check(_read(args))
    stats = measure(result, basis=args.days, holidays=holidays, group_by=args.by)
    print(report.measure_text(stats, result, args.days))
    if args.report:
        args.report.write_text(report.measure_markdown(stats, result, args.days), encoding="utf-8")
    if args.json:
        args.json.write_text(
            json.dumps(report.measure_json(stats, result), indent=2) + "\n", encoding="utf-8"
        )
    return 0


def _price(parser: argparse.ArgumentParser, args: argparse.Namespace) -> int:
    if args.rate is not None and args.rate < 0:
        parser.error("--rate must not be negative")
    if args.interest is None:
        for name in ("csv", "as_of", "overdue_day", "rates"):
            if getattr(args, name) is not None:
                parser.error(f"--{name.replace('_', '-')} works only with --interest")
    if args.report is not None and args.offers is None and args.interest is None:
        parser.error("--report works only with --offers or --interest")
    if args.interest is not None:
        result = check(
            read_export(args.interest), overdue_day=args.overdue_day or 31, rates=_rates(args)
        )
        priced = statutory_interest(result, args.as_of)
        print(report.verdict(result))
        print(report.interest_text(priced))
        if args.report:
            args.report.write_text(report.interest_markdown(priced), encoding="utf-8")
        if args.csv:
            args.csv.write_text(report.interest_csv(priced), encoding="utf-8")
        return 0 if result.passed else 1
    if args.fee is not None:
        if args.days_earlier is None:
            parser.error("--fee needs --days-earlier")
        cost = early_payment_cost(args.fee, args.days_earlier)
        print(report.offer_text(cost, "Early payment", args.rate))
    elif args.terms is not None:
        print(report.offer_text(terms_cost(args.terms), f"Terms {args.terms}", args.rate))
    elif args.amount is not None:
        if args.days is None or args.rate is None:
            parser.error("--amount needs --days and --rate")
        print(report.wait_text(cost_of_waiting(args.amount, args.rate, args.days)))
    else:
        offer_file = read_offer_file(args.offers)
        print(report.offers_text(offer_file.offers))
        if args.report:
            args.report.write_text(
                report.offers_markdown(
                    offer_file.offers, args.offers.name, args.rate, offer_file.notes
                ),
                encoding="utf-8",
            )
    return 0


def _aging(args: argparse.Namespace) -> int:
    if args.json:
        raise ValueError("aging supports --report, --csv and --summary-csv")
    result = check(_read(args))
    snapshot = aging(result, args.as_of, args.start_field)
    markdown = aging_markdown(snapshot)
    print(markdown, end="")
    if args.report:
        args.report.write_text(markdown, encoding="utf-8")
    if args.csv:
        args.csv.write_text(aging_csv(snapshot), encoding="utf-8")
    if args.summary_csv:
        args.summary_csv.write_text(aging_csv(snapshot, summary=True), encoding="utf-8")
    return 0 if result.passed else 1


def _calendar(args: argparse.Namespace) -> int:
    calendar = read_calendar(
        args.file,
        cutoff_column=args.cutoff_column,
        payment_column=args.payment_column,
        overdue_day=args.overdue_day,
    )
    print(report.calendar_text(calendar))
    if args.report:
        args.report.write_text(report.calendar_markdown(calendar), encoding="utf-8")
    if args.csv:
        args.csv.write_text(report.calendar_csv(calendar), encoding="utf-8")
    return 0


def _contract() -> int:
    print(f"invoice-clock data contract {CONTRACT_VERSION}")
    print("fields: " + ", ".join(FIELDS))
    print("dates never run backwards: " + " <= ".join(CHAIN))
    for profile in PROFILES.values():
        print(f"profile {profile.name}: {profile.description}")
        print(f"  required: {', '.join(profile.required)}; window anchor: {profile.anchor}")
    for rule, (severity, meaning) in ALL_RULES.items():
        print(f"{rule} {severity:<7} {meaning}")
    return 0
