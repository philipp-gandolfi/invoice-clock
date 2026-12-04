# invoice-clock

[![tests](https://github.com/philipp-gandolfi/invoice-clock/actions/workflows/tests.yml/badge.svg)](https://github.com/philipp-gandolfi/invoice-clock/actions/workflows/tests.yml)

**Every invoice has a clock. invoice-clock checks the dates behind a payment export line by line, measures each stretch from invoice to payment with a label that says what it measures, and prices every day of waiting.**

Status: `alpha` · Apache 2.0 · Python 3.11 or later, standard library only · [Calculator in your browser](https://philipp-gandolfi.github.io/invoice-clock/) · [Case study: What waiting costs Chicago](case-studies/chicago-2026/)

## Try it in five minutes

With [uv](https://docs.astral.sh/uv/):

```sh
git clone https://github.com/philipp-gandolfi/invoice-clock
cd invoice-clock
uv run invoice-clock check examples/model-city-2024h1.csv     # finds the broken rows, exit status 1
uv run invoice-clock measure examples/model-city-2024h1.csv   # each stretch of the clock, labeled
uv run invoice-clock price --fee 3 --days-earlier 33          # what quick pay costs a year
```

With pip and Python 3.11 or later:

```sh
git clone https://github.com/philipp-gandolfi/invoice-clock
cd invoice-clock
python3 -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install .
invoice-clock check examples/model-city-2024h1.csv
```

If you only want to look: [check report](examples/reports/check-model-city.md) · [measure report](examples/reports/measure-model-city.md) · [by unit](examples/reports/measure-model-city-by-unit.md) · [offers priced](examples/reports/price-carrier-offers.md).

## What you will see

The example is a synthetic payment export of a fictional city: 2,000 rows, eight units, and defects of the kinds a real audit found.

```
$ invoice-clock check examples/model-city-2024h1.csv
invoice-clock check: model-city-2024h1.csv (payer profile, 2,000 rows)
FAIL: 41 errors on 41 rows, 15 warnings, 392 notices. 1,959 rows have no error and count in measure.
  line 39    P-2024-00033   IC-001 error   finance_received_date: (empty)
  line 140   P-2024-00134   IC-002 error   finance_received_date: 2024-01-23 is before approved_date 2024-01-27
  ...

$ invoice-clock measure examples/model-city-2024h1.csv
invoice-clock measure: model-city-2024h1.csv (payer profile, calendar days)
check: 41 errors on 41 rows; those rows are left out
stretch      from -> to                                        n  left out  median   p90 within 30 days
intake       invoice_date -> received_date                 1,959        41       7    19            97%
review       received_date -> approved_date                1,959        41      16    61            74%
handoff      approved_date -> finance_received_date        1,959        41       4     8           100%
finance      finance_received_date -> paid_date            1,959        41       4     7           >99%
department   received_date -> finance_received_date        1,959        41      21    66            67%
total        received_date -> paid_date                    1,959        41      25    72            60%
vendor_wait  invoice_date -> paid_date                     1,959        41      36    84            39%
Each number measures one stretch of the clock. A short stretch in finance and a long wait for the vendor can both be true in the same export, so read every number with its stretch.

$ invoice-clock price --fee 3 --days-earlier 33 --rate 4.05
Early payment: 3% fee for being paid 33 days earlier
Effective yearly cost: 34.2% simple, 40.1% compounded
Reference rate 4.05% a year: the simple cost is 8.4 times as high
```

In this synthetic export, the finance step takes a median of 2 business days (`--days business`), while one invoice in ten waits 84 calendar days or more from its invoice date [CHI-016]. Both numbers are true. They time different stretches, and invoice-clock never prints one without saying which.

## Why this exists

In August 2026, Chicago's Inspector General tried to test the City's goal of paying contractors within 30 days and found that the payment records cannot show whether it is met [CHI-001]. The financial system takes blank, reversed and future dates, and some departments type the receipt date into the invoice date field [CHI-003]. No single system follows an invoice from receipt to payment [CHI-005]. Budget hearings heard 120 days, seven business days and two days, and only the first figure likely counted the time in other departments [CHI-006]. The audit recommends a data dictionary and date controls for the City's next system [CHI-007].

invoice-clock is one open way to write such a dictionary down and test it. It is not limited to Chicago: any payer, vendor or carrier with dates in a spreadsheet can use it. The [case study](case-studies/chicago-2026/) tells the whole story, with every cited fact traced to a source in the [claims ledger](case-studies/chicago-2026/claims-ledger.md).

## The data contract

One row per invoice, ISO dates (`YYYY-MM-DD`), in CSV. The full contract is [contract/invoice-clock.contract.yaml](contract/invoice-clock.contract.yaml), with a [JSON Schema](contract/invoice-clock.schema.json) for single records and a [mapping](docs/mapping.md) to the four dates of Chicago's financial system.

| Field | Meaning |
|---|---|
| `record_id`, `payer_unit`, `payee_id` | The invoice, the paying unit and the vendor, as a pseudonymous ID |
| `amount`, `currency` | Greater than zero, dot for decimals; ISO code such as `USD` |
| `payee_size` | Optional: `small`, `mwdbe` or `other` |
| `service_date` | Work delivered (optional) |
| `invoice_date` | The date on the vendor's invoice |
| `received_date` | The paying unit confirmed the invoice complete |
| `approved_date` | The paying unit approved it (optional) |
| `finance_received_date` | The central finance office received it |
| `due_date` | Payment date the contract allows (optional; may lie in the future) |
| `paid_date` | Payment made |

The dates never run backwards: `invoice_date ≤ received_date ≤ approved_date ≤ finance_received_date ≤ paid_date`. Two profiles say what a file must carry. `payer` is a payer's payment export and needs `invoice_date`, `received_date`, `finance_received_date` and `paid_date`. `vendor` is a vendor's own list and needs only `invoice_date`; invoices without `paid_date` count as open.

Optional comment lines before the header carry the file's metadata: `# profile: payer`, `# export_date: 2024-07-15`, `# window: 2024-01-01..2024-06-30`.

| Rule | Severity | What `check` reports |
|---|---|---|
| `IC-001` | error | A required value is missing, or a value cannot be read |
| `IC-002` | error | Dates run backwards, or the due date lies before the invoice date |
| `IC-003` | error | A date other than the due date lies after the export date |
| `IC-004` | warning | The anchor date lies outside the reporting window, or a date lies more than 730 days before it |
| `IC-005` | warning | One unit has the invoice date equal to the receipt date on most rows |
| `IC-006` | error | The amount is missing, unreadable, zero or negative |
| `IC-007` | error | A record ID appears more than once |
| `IC-008` | info | Paid after the due date |

Without an export date or a reporting window in the file, `IC-003` or `IC-004` cannot run, and `check` says so.

## Commands

| Command | What it does |
|---|---|
| `invoice-clock check FILE` | Tests every row; exit status 1 on any error. `--report` writes Markdown, `--json` writes JSON. |
| `invoice-clock measure FILE` | Median, 90th percentile and share within 30 days for each stretch. `--days business` counts weekdays, `--holidays FILE` leaves out holidays, `--by payer_unit` measures each unit. Rows with an error are left out and counted. |
| `invoice-clock price --fee 3 --days-earlier 33` | Yearly cost of an early-payment fee; `--terms "2/10 net 30"` reads discount terms; `--offers FILE` compares several offers; `--rate` adds a reference rate. |
| `invoice-clock price --amount 100000 --days 90 --rate 4.05` | What an amount could have earned while it waited. |
| `invoice-clock contract` | The contract in short. |

The [calculator](https://philipp-gandolfi.github.io/invoice-clock/) runs the `price` formulas in the browser, for anyone without Python. Both are tested against the same [reference values](tests/fixtures/price_reference.json).

## Honest limits

- Every example runs on synthetic model data. invoice-clock has not been tested against a real export from any city or company.
- Public payment data rarely carries the dates this needs. Chicago's public Payments dataset, for one, has a check date but no invoice or receipt date [CHI-015].
- Business days count weekdays and optional holidays you supply, not any official calendar.
- The interest figures are illustrations, not legal or financial advice. Chicago exempted itself from the Illinois prompt-payment act in 1987 [CHI-008].

## How it was built

Philipp Gandolfi specified the contract, the rules and the acceptance tests from his work in freight forwarding, where a shipment moves only when its documents are complete and in order. The code was implemented with AI coding assistants, and acceptance is defined by the tests: pytest and Hypothesis for the Python package, Node's test runner for the calculator, and [claims-ledger-check](https://github.com/philipp-gandolfi/claims-ledger-check), which confirms that every cited claim has a sourced row in the ledger and avoids the wording that row prohibits. All of them run on every push; whether a source supports a claim stays a human judgment.

invoice-clock belongs with [Control Before Scale](https://github.com/philipp-gandolfi/control-before-scale), where every business object gets a home, and with [cw1kit](https://github.com/philipp-gandolfi/cw1kit), which checks a freight system's export against an open contract the same way.

## License

Apache 2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE). Contributions are welcome; see [CONTRIBUTING](CONTRIBUTING.md).

Independent open-source project. Not affiliated with or endorsed by the City of Chicago, its Office of Inspector General, or Cook County.

## Contact

Philipp Gandolfi · [philipp.gandolfi@gmail.com](mailto:philipp.gandolfi@gmail.com) · [LinkedIn](https://www.linkedin.com/in/grinderxxi)
