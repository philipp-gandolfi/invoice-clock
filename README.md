# invoice-clock

[![tests](https://github.com/philipp-gandolfi/invoice-clock/actions/workflows/tests.yml/badge.svg)](https://github.com/philipp-gandolfi/invoice-clock/actions/workflows/tests.yml)

**Every invoice has a clock. invoice-clock checks the dates behind a payment export line by line, measures each stretch from invoice to payment with a label that says what it measures, and prices every day of waiting.**

Status: `alpha` · Apache 2.0 · Python 3.11 or later, standard library only · [Calculator in your browser](https://philipp-gandolfi.github.io/invoice-clock/) · Case studies: [What waiting costs Chicago](case-studies/chicago-2026/), [Who waits in Los Angeles](case-studies/los-angeles-2026/), [The 31st day in Houston](case-studies/houston-2026/)

## Try it in five minutes

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/philipp-gandolfi/invoice-clock?quickstart=1)

**No install:** open a codespace, wait until the terminal is ready (about two minutes), then run `invoice-clock check examples/model-city-2024h1.csv`. A codespace runs on the free monthly hours of your own GitHub account.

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
FAIL: 43 errors on 43 rows, 15 warnings, 392 notices. 1,947 rows count in measure; 10 rows without an error have paid_date outside the reporting window and are left out.
  line 39    P-2024-00033   IC-001 error   finance_received_date: (empty)
  line 140   P-2024-00134   IC-002 error   finance_received_date: 2024-01-23 is before approved_date 2024-01-27
  ...

$ invoice-clock measure examples/model-city-2024h1.csv
invoice-clock measure: model-city-2024h1.csv (payer profile, calendar days)
Left out: 43 rows with an error in check; 10 rows with paid_date outside the reporting window.
stretch      from -> to                                        n  no date  left out  median   p90 within 30 days
intake       invoice_date -> received_date                 1,947        0        53       7    19            97%
review       received_date -> approved_date                1,947        0        53      16    61            74%
handoff      approved_date -> finance_received_date        1,947        0        53       4     8           100%
finance      finance_received_date -> paid_date            1,947        0        53       4     7           100%
department   received_date -> finance_received_date        1,947        0        53      21    66            67%
total        received_date -> paid_date                    1,947        0        53      25    70            60%
vendor_wait  invoice_date -> paid_date                     1,947        0        53      36    83            39%
Each number measures one stretch of the clock. A short stretch in finance and a long wait for the vendor can both be true in the same export, so read every number with its stretch.

$ invoice-clock price --fee 3 --days-earlier 33 --rate 4.05
Early payment: 3% fee for being paid 33 days earlier
Effective yearly cost: 34.2% simple, 40.1% compounded
Reference rate for comparison: 4.05% a year
```

In this synthetic export, the finance step takes a median of 2 business days (`--days business`), while one invoice in ten waits 83 calendar days or more from its invoice date [CHI-016]. Both numbers are true. They time different stretches, and invoice-clock never prints one without saying which.

## Why this exists

In August 2026, Chicago's Inspector General found that the City's records could not show whether it met its goal of paying contractors within 30 days of receiving a complete and accurate invoice [CHI-001] [CHI-002]. The financial system takes blank, reversed and future dates, and some departments type the receipt date into the invoice date field [CHI-003]. No single system follows an invoice from receipt to payment [CHI-005]. At hearings on the 2024, 2025 and 2026 budgets, the Department of Finance gave estimates of 120 days, seven business days and two days; the auditors said only the first likely included time in other departments [CHI-006]. The audit recommends a data dictionary and date controls for the City's next system [CHI-007].

invoice-clock is one open way to write such a dictionary down and test it. It is not limited to Chicago: any payer, vendor or carrier with dates in a spreadsheet can use it. The [case study](case-studies/chicago-2026/) tells the whole story, with every cited fact traced to a source in the [claims ledger](case-studies/chicago-2026/claims-ledger.md).

## Los Angeles pass-through extension

The profile `pass_through` covers linked funding records and contract aging. The [Los Angeles case study](case-studies/los-angeles-2026/) traces the public reporting request and funding changes. The [mapping](docs/pass-through-mapping.md) defines initial submission, confirmed completeness, funder request and payment, provider advance and final settlement. [LA-011] [LA-013]

```sh
invoice-clock check examples/pass-through-la-synthetic.csv
invoice-clock measure examples/pass-through-la-synthetic.csv
invoice-clock aging examples/pass-through-la-synthetic.csv --by contract \
  --as-of 2026-03-04 --report aging.md \
  --csv aging-invoices.csv --summary-csv aging-contracts.csv
```

The demonstration is SYNTHETIC. The [monthly report template](docs/aging-report-template.md) explains how to supply one City cash request per row for the public City report. It uses actual first receipt as `submitted_date`, with `received_date` retaining its original complete-and-accurate definition. The [five-row historical evidence extract](examples/public/city-cash-request-observations-2026-12-06.csv) preserves source observations and empty full-settlement fields. [LA-010] [LA-011]

`pass_through` requires the vendor-profile fields and `contract_id`. It accepts all existing date fields plus the new fields documented in the mapping. Rules `IC-009` through `IC-015` apply to this profile. Missing optional endpoints remain unmeasured, and explicit reimbursement rows supply the intermediary stretches. Advances have their own date and deadline. [LA-011] [LA-013]

Aging counts calendar days from `submitted_date` to the close-of-day cutoff by default. It includes all input history and reports rows omitted for input errors, missing starts, future starts or settlement by cutoff. It requires an export date on or after the cutoff. `--start-field` can select invoice issue, confirmed completeness, or funding-request issue instead. `--csv` writes invoice details and `--summary-csv` writes contract/currency summaries. A 30+ review flag and a separate over-30 flag identify their exact boundaries. Explanation cells remain empty for documented staff input. Partial payments require balance reconciliation before face values can represent payables. [LA-011]

## Texas: the statutory clock

Texas law gives the clock a price. A payment by a state agency, city or county is generally overdue on the 31st day after the latest of three dates: the goods arrive, the service is completed, the invoice is received [TX-001]. Interest then runs until the payment is mailed or sent, at a rate fixed for each state fiscal year [TX-002] [TX-004]. The profile `texas` computes that day for every invoice, flags the invoices paid or still open after it, and prices each day with the rate of the fiscal year in which the payment became overdue. The [Houston case study](case-studies/houston-2026/) shows what that answers for the City of Houston and Harris County.

```sh
invoice-clock check examples/texas-model-county-synthetic.csv          # exit status 1: four defects
invoice-clock measure examples/texas-model-county-synthetic.csv        # the statutory stretch and the rest
invoice-clock price --interest examples/texas-model-county-synthetic.csv --report interest.md --csv interest.csv
invoice-clock calendar examples/public/harris-county-payment-calendar-2027.csv
```

If you only want to look: [check](examples/reports/check-texas-model-county.md) · [measure](examples/reports/measure-texas-model-county.md) · [interest](examples/reports/interest-texas-model-county.md) · [2027 calendar](examples/reports/calendar-harris-county-2027.md).

The model county is SYNTHETIC. The calendar is a public extract: the 21 payment runs of Harris County's published 2027 schedule [TX-010]. `calendar` reads any such schedule and shows the receipt days whose earliest scheduled payment already falls on or after day 31, before anyone has reviewed the invoice. On the published 2027 schedule, an invoice received on July 24 meets its next run on Sept. 16, with electronic settlement four days later [TX-011] [TX-012].

`texas` needs the vendor-profile fields and `received_date`, the day the paying entity received the invoice that starts the clock. It adds `goods_received_date`, `service_completed_date`, `dispute_notice_date` and `interest_paid`. Rules `IC-020` to `IC-028` apply to this profile. A row with a dispute notice is reported but left out of the interest total, because the law makes that interest depend on how the dispute ends [TX-003]. `--overdue-day 46` applies the longer period for a governing body that meets once a month or less, and `--rates FILE` adds a fiscal year the built-in table does not have yet. The [field mapping](docs/texas-mapping.md) translates the statute, the City of Houston's payment procedure and Harris County's vendor guidance into the fields [TX-001] [TX-009] [TX-013].

## The data contract

One row per invoice, ISO dates (`YYYY-MM-DD`), in CSV. The full contract is [contract/invoice-clock.contract.yaml](contract/invoice-clock.contract.yaml), with a [JSON Schema](contract/invoice-clock.schema.json) for single records and a [mapping](docs/mapping.md) to the four dates of Chicago's financial system.

| Field | Meaning |
|---|---|
| `record_id`, `payer_unit`, `payee_id` | The invoice (one row per invoice), the paying unit and the vendor, as a pseudonymous ID |
| `amount`, `currency` | Greater than zero, dot for decimals; ISO 4217 code such as `USD` (the format is checked, not the list of codes) |
| `payee_size` | Optional: `small`, `mwdbe` or `other` |
| `service_date` | Work delivered (optional) |
| `invoice_date` | The date on the vendor's invoice |
| `received_date` | The paying unit confirmed the invoice complete |
| `approved_date` | The paying unit approved it (optional) |
| `finance_received_date` | The central finance office received it |
| `due_date` | Payment date the contract allows (optional; may lie in the future) |
| `paid_date` | Payment made |

The dates never run backwards: `invoice_date ≤ received_date ≤ approved_date ≤ finance_received_date ≤ paid_date`. The original two profiles say what a version 0.1 file must carry. Both need `record_id`, `payer_unit`, `payee_id`, `amount` and `currency`. `payer` is a payer's payment export, one row per paid invoice, and also needs `invoice_date`, `received_date`, `finance_received_date` and `paid_date`. `vendor` is a vendor's own list and needs only `invoice_date` among the dates; invoices without `paid_date` count as open.

Optional comment lines before the header carry the file's metadata: `# profile: payer`, `# export_date: 2024-07-15`, `# window: 2024-01-01..2024-06-30`. A key written without a value, such as `# export_date:`, stops the run with a message. Other comment lines, such as a note that the data are synthetic, appear in every report.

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
| `IC-009` | error | The provider submitted before the service period ended |
| `IC-010` | error | Funder payment predates the funding request |
| `IC-011` | error | Funding dates need a funder ID |
| `IC-012` | error | Reimbursement is out of order on a linked invoice |
| `IC-013` | error | A provider advance follows settlement or conflicts with reimbursement |
| `IC-014` | info | Provider submission is after its scheduled due date |
| `IC-015` | info | Provider advance is after its scheduled due date |
| `IC-020` | error | The dispute notice predates the invoice receipt |
| `IC-021` | warning | Payment predates the recorded goods receipt or service completion |
| `IC-022` | info | No goods receipt or service completion is recorded; the clock starts at invoice receipt |
| `IC-023` | info | Paid after the statutory period |
| `IC-024` | info | Open past the statutory period on the export date |
| `IC-025` | info | A dispute notice is recorded; interest depends on how the dispute is resolved |
| `IC-026` | info | The dispute notice came more than 21 days after invoice receipt |
| `IC-027` | warning | No interest rate is on file for the fiscal year in which the payment became overdue |
| `IC-028` | info | Recorded interest differs from the computed statutory interest |

Without an export date or a reporting window in the file, `IC-003` or `IC-004` cannot run, and `check` says so. `IC-007` marks every row that shares a record ID, and `measure` leaves all of them out, so the order of the rows cannot change a number. A row whose anchor date (`paid_date` for a payer, `invoice_date` for a vendor) lies outside the reporting window is flagged by `IC-004` and left out of `measure`. The CSV is read strictly: a quotation mark that is never closed stops the run with the line where the record starts, instead of swallowing the rows after it.

## Commands

| Command | What it does |
|---|---|
| `invoice-clock check FILE` | Tests every row; exit status 1 on any error. `--report` writes Markdown, `--json` writes JSON. |
| `invoice-clock measure FILE` | Median, 90th percentile and share within 30 days for each stretch. `--days business` counts weekdays, `--holidays FILE` leaves out holidays, `--by payer_unit` measures each unit. Each stretch reports the rows it measured (n), the rows that lack a date it needs (no date) and the rows left out for an error or an anchor date outside the window. |
| `invoice-clock price --fee 3 --days-earlier 33` | Yearly cost of an early-payment fee; `--terms "2/10 net 30"` reads discount terms; `--offers FILE` compares several offers; `--rate` shows a reference rate for comparison. |
| `invoice-clock price --amount 100000 --days 90 --rate 4.05` | What an amount could have earned while it waited. |
| `invoice-clock price --interest FILE` | Texas: statutory interest per invoice and in total, with the rate and its source. `--as-of` ages open invoices to a day, `--overdue-day 46` and `--rates FILE` as above, `--report` and `--csv` write the invoices. |
| `invoice-clock calendar FILE` | The wait a payment calendar sets by itself: for each gap between two runs, the longest wait and the receipt days paid on or after day 31. `--payment-column court_date` counts to the run date instead of settlement. |
| `invoice-clock aging FILE --as-of YYYY-MM-DD --by contract` | Contract and invoice ages, Markdown and CSV, blank explanations, and omission counts. Exit 1 for validation errors and 2 for unreadable input or invalid options. |
| `invoice-clock contract` | The contract in short. |

Medians, percentiles and the 30-day share cover the measured rows only. A payer export lists paid invoices, so its shares describe paid invoices; open invoices need their own count of age, which the vendor profile gives as `open_age`.

The [calculator](https://philipp-gandolfi.github.io/invoice-clock/) runs the `price` formulas in the browser, for anyone without Python. Both are tested against the same [reference values](tests/fixtures/price_reference.json), including the inputs they refuse.

## Honest limits

- Runnable model exports are SYNTHETIC. The historical public evidence extract has source-specific columns and missing full-settlement dates. Operational measurement against a complete City export remains open. [LA-010]
- Public payment data rarely carries the dates this needs. Chicago's public Payments dataset, for one, has a check date but no invoice or receipt date [CHI-015].
- Business days count weekdays and optional holidays you supply, not any official calendar.
- The interest figures are illustrations, not legal or financial advice. Chicago exempted itself from the Illinois prompt-payment act in 1987 [CHI-008].
- The `texas` profile reads Government Code chapter 2251 for measurement only. It does not decide whether a dispute is bona fide, whether an exception applies or whether interest is owed; partial payments, early-payment discounts and subcontractor payments are outside it [TX-001] [TX-003].
- The 4.05% reference rate in the examples is the October 2026 three-month Treasury bill rate on a discount basis (FRED series TB3MS). It is shown for comparison only; the yearly cost of a fee is computed on the amount paid out, so the two rates are not on the same basis.

## How it was built

Philipp Gandolfi specified the contract, the rules and the acceptance tests from his work in freight forwarding, where a shipment moves only when its documents are complete and in order. The code was implemented with AI coding assistants, and acceptance is defined by the tests: pytest and Hypothesis for the Python package, Node's test runner for the calculator, and [claims-ledger-check](https://github.com/philipp-gandolfi/claims-ledger-check), which checks claim references, source entries and prohibited wording in the reports. They run on pushes to main and on pull requests. A reviewer verifies each claim against its source.

invoice-clock belongs with [Control Before Scale](https://github.com/philipp-gandolfi/control-before-scale), where every business object gets a home, and with [cw1kit](https://github.com/philipp-gandolfi/cw1kit), which checks a freight system's export against an open contract the same way.

## License and citation

Apache 2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE). Contributions are welcome; see [CONTRIBUTING](CONTRIBUTING.md).

Independent open-source project. Not affiliated with or endorsed by the City of Chicago, its Office of Inspector General, or Cook County.

Independent open-source project. Not affiliated with or endorsed by the City of Los Angeles, the County of Los Angeles, the Los Angeles Homeless Services Authority or any of their departments.

Independent open-source project. Not affiliated with or endorsed by the State of Texas, Harris County, the City of Houston or any of their offices.

## Contact

Philipp Gandolfi · [philipp.gandolfi@gmail.com](mailto:philipp.gandolfi@gmail.com) · [LinkedIn](https://www.linkedin.com/in/grinderxxi)
