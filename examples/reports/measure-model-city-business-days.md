# invoice-clock measure

File: `model-city-2024h1.csv` · Profile: payer · Export date: 2024-07-15 · Window: 2024-01-01 to 2024-06-30 · Rows: 2,000
> SYNTHETIC MODEL DATA. No real records.
> A fictional city's payment export, first half of 2024. Units, vendors and amounts are invented; the defects are illustrative.

Unit: business days. Rows with an error in `check` are left out; each line says how many.

| Stretch | Measures | From → to | n | Left out | Median | 90th percentile | Within 30 business days |
|---|---|---|---:|---:|---:|---:|---:|
| intake | invoice date to complete invoice received | invoice_date → received_date | 1,959 | 41 | 5 | 14 | >99% |
| review | received to approved, where approved_date exists | received_date → approved_date | 1,959 | 41 | 12 | 44 | 83% |
| handoff | approved to receipt in finance, where approved_date exists | approved_date → finance_received_date | 1,959 | 41 | 3 | 6 | 100% |
| finance | receipt in finance to payment | finance_received_date → paid_date | 1,959 | 41 | 2 | 5 | >99% |
| department | complete invoice received to receipt in finance | received_date → finance_received_date | 1,959 | 41 | 15 | 47 | 80% |
| total | complete invoice received to payment | received_date → paid_date | 1,959 | 41 | 18 | 52 | 76% |
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 1,959 | 41 | 26 | 60 | 62% |

Each number measures one stretch of the clock. A short stretch in finance and a long wait for the vendor can both be true in the same export, so read every number with its stretch.
