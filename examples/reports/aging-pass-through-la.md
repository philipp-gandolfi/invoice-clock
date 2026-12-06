# Open invoice report

File `pass-through-la-synthetic.csv`. As of 2026-03-04, close of day.
Calendar days from `submitted_date` to `as_of`.
An invoice is settled when `paid_date` is on or before the cutoff.

> SYNTHETIC MODEL DATA. No real records.
> Fictional dates illustrate late submissions, open invoices and a provider advance.
> Designed independently of the audit records. Amounts and dates are fictional.

Included 7 of 12 input rows. Omitted error=0, missing_start=0, not_yet_started=0, settled_by_as_of=5.
The historical snapshot includes rows across the file's entire reporting window.
The 30+ flag starts at 30 days. The over-30 flag starts at 31 days.
Face value totals cover fully unpaid invoices. Confirm remaining balances separately when an invoice has partial payments.

## By contract

| Payer unit | Contract | Currency | Open | Face value | Median days | Oldest days | 30+ | Over 30 | Explanation |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| Intermediary-A | CONTRACT-A | USD | 1 | 1000.00 | 44 | 44 | 1 | 1 |  |
| Intermediary-A | CONTRACT-B | USD | 6 | 6000.00 | 31 | 42 | 4 | 3 |  |

## Invoice detail

| Line | Payer unit | Contract | Invoice | Currency | Face value | Start date | Days open | 30+ | Over 30 | Explanation |
|---:|---|---|---|---|---:|---|---:|---|---|---|
| 12 | Intermediary-A | CONTRACT-A | SYNTHETIC-LA-006 | USD | 1000.00 | 2026-01-19 | 44 | true | true |  |
| 13 | Intermediary-A | CONTRACT-B | SYNTHETIC-LA-007 | USD | 1000.00 | 2026-01-21 | 42 | true | true |  |
| 14 | Intermediary-A | CONTRACT-B | SYNTHETIC-LA-008 | USD | 1000.00 | 2026-01-25 | 38 | true | true |  |
| 15 | Intermediary-A | CONTRACT-B | SYNTHETIC-LA-009 | USD | 1000.00 | 2026-01-31 | 32 | true | true |  |
| 16 | Intermediary-A | CONTRACT-B | SYNTHETIC-LA-010 | USD | 1000.00 | 2026-02-02 | 30 | true | false |  |
| 17 | Intermediary-A | CONTRACT-B | SYNTHETIC-LA-011 | USD | 1000.00 | 2026-02-15 | 17 | false | false |  |
| 18 | Intermediary-A | CONTRACT-B | SYNTHETIC-LA-012 | USD | 1000.00 | 2026-02-20 | 12 | false | false |  |
