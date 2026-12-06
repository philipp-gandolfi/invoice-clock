# Monthly invoice status by contract

Independent open-source project. Not affiliated with or endorsed by the City of Los Angeles, the County of Los Angeles, the Los Angeles Homeless Services Authority or any of their departments.

The Council adopted the April 15 committee report on April 29, 2026. Its recommendation 4 calls for public monthly invoice status by contract, quarterly Council updates, and explanations for invoices pending longer than 30 days. Recommendations 4 and 6 also cover agreements, amendments and subcontractor reporting. This template supplies the invoice component. [LA-007]

## Prepare the monthly snapshot

Use the complete cash-request ledger with one LAHSA-to-City request per row. Copy actual City receipt into `submitted_date` and final City settlement into `paid_date`. Include an `export_date` at least as recent as the cutoff. Use the real close-of-month date in place of the SYNTHETIC demonstration below.

```sh
invoice-clock check examples/pass-through-la-synthetic.csv
invoice-clock aging examples/pass-through-la-synthetic.csv --by contract \
  --as-of 2026-03-04 --report aging.md \
  --csv aging-invoices.csv --summary-csv aging-contracts.csv
```

The demonstration contains SYNTHETIC provider invoices. Its generated [report](../examples/reports/aging-pass-through-la.md) shows the output layout. For the public City report, supply the separate City cash-request ledger described above. [LA-011] [LA-012]

| Publication field | Source or rule |
|---|---|
| As-of date, close of day | Explicit `--as-of` |
| Contract | `contract_id` |
| Invoice/request ID | `record_id` |
| Receipt date | `submitted_date`, actual first receipt |
| Days pending | Calendar days from `submitted_date` to cutoff |
| Review flag at 30 days | `age_30_plus`, true at 30 or more |
| Explanation required by over-30 threshold | `pending_over_30`, true above 30 |
| Explanation | Blank for staff to enter a verified account |
| Source line | Original physical CSV line |
| Contract summary | Open count, currency, face value, median and oldest age |

## Publication checks

Confirm the dates, input coverage and remaining balances with the ledger owner. Complete the explanation for each `pending_over_30=true` invoice. Enter the report author and verified publication date in the publishing system. Publish the invoice details and contract summary together. Explanations should identify the documented processing stage and next action.

The report lists every omitted-row count. A settlement after the cutoff remains open at that cutoff. A settlement on the cutoff is closed. Missing receipt dates stay in “missing_start.” Reporting-window filters used by `measure` do not remove old open invoices from `aging`. All ages use calendar days. The 30-day review flag provides an early review at the boundary, while the separate over-30 flag follows the adopted wording. [LA-011]

A fully unpaid invoice contributes its original face value. Partial payments require reconciliation against a transaction ledger. Each currency has its own contract summary. The reason column remains empty until staff supplies evidence. A days-pending flag measures age and supports review. Contractual due dates and legal conclusions require separate analysis. [LA-011]

The [data assessment](../case-studies/los-angeles-2026/data-assessment.md) documents the public source coverage. The September 2026 advance model and monthly cash activity report introduce further cash-management information, including advances and balances. Preserve those reports alongside invoice status. [LA-009]
