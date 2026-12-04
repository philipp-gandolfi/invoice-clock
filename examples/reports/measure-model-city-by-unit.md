# invoice-clock measure

File: `model-city-2024h1.csv` · Profile: payer · Export date: 2024-07-15 · Window: 2024-01-01 to 2024-06-30 · Rows: 2,000
> SYNTHETIC MODEL DATA. No real records.
> A fictional city's payment export, first half of 2024. Units, vendors and amounts are invented; the defects are illustrative.

Unit: calendar days. Rows with an error in `check` are left out; each line says how many.

| Stretch | Measures | From → to | n | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|
| intake | invoice date to complete invoice received | invoice_date → received_date | 1,959 | 41 | 7 | 19 | 97% |
| review | received to approved, where approved_date exists | received_date → approved_date | 1,959 | 41 | 16 | 61 | 74% |
| handoff | approved to receipt in finance, where approved_date exists | approved_date → finance_received_date | 1,959 | 41 | 4 | 8 | 100% |
| finance | receipt in finance to payment | finance_received_date → paid_date | 1,959 | 41 | 4 | 7 | >99% |
| department | complete invoice received to receipt in finance | received_date → finance_received_date | 1,959 | 41 | 21 | 66 | 67% |
| total | complete invoice received to payment | received_date → paid_date | 1,959 | 41 | 25 | 72 | 60% |
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 1,959 | 41 | 36 | 84 | 39% |

## Unit A

| Stretch | Measures | From → to | n | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|
| intake | invoice date to complete invoice received | invoice_date → received_date | 343 | 5 | 9 | 20 | 97% |
| review | received to approved, where approved_date exists | received_date → approved_date | 343 | 5 | 9 | 24 | 94% |
| handoff | approved to receipt in finance, where approved_date exists | approved_date → finance_received_date | 343 | 5 | 4 | 8 | 100% |
| finance | receipt in finance to payment | finance_received_date → paid_date | 343 | 5 | 4 | 7 | >99% |
| department | complete invoice received to receipt in finance | received_date → finance_received_date | 343 | 5 | 14 | 30 | 91% |
| total | complete invoice received to payment | received_date → paid_date | 343 | 5 | 18 | 36 | 86% |
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 343 | 5 | 28 | 50 | 59% |

## Unit B

| Stretch | Measures | From → to | n | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|
| intake | invoice date to complete invoice received | invoice_date → received_date | 262 | 10 | 8 | 19 | 97% |
| review | received to approved, where approved_date exists | received_date → approved_date | 262 | 10 | 12 | 26 | 93% |
| handoff | approved to receipt in finance, where approved_date exists | approved_date → finance_received_date | 262 | 10 | 4 | 8 | 100% |
| finance | receipt in finance to payment | finance_received_date → paid_date | 262 | 10 | 4 | 7 | >99% |
| department | complete invoice received to receipt in finance | received_date → finance_received_date | 262 | 10 | 17 | 34 | 85% |
| total | complete invoice received to payment | received_date → paid_date | 262 | 10 | 21 | 39 | 78% |
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 262 | 10 | 31 | 51 | 47% |

## Unit C

| Stretch | Measures | From → to | n | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|
| intake | invoice date to complete invoice received | invoice_date → received_date | 280 | 3 | 7 | 20 | 96% |
| review | received to approved, where approved_date exists | received_date → approved_date | 280 | 3 | 17 | 44 | 77% |
| handoff | approved to receipt in finance, where approved_date exists | approved_date → finance_received_date | 280 | 3 | 4 | 8 | 100% |
| finance | receipt in finance to payment | finance_received_date → paid_date | 280 | 3 | 3 | 7 | 99% |
| department | complete invoice received to receipt in finance | received_date → finance_received_date | 280 | 3 | 22 | 49 | 68% |
| total | complete invoice received to payment | received_date → paid_date | 280 | 3 | 25 | 54 | 60% |
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 280 | 3 | 35 | 68 | 39% |

## Unit D

| Stretch | Measures | From → to | n | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|
| intake | invoice date to complete invoice received | invoice_date → received_date | 237 | 3 | 8 | 19 | 98% |
| review | received to approved, where approved_date exists | received_date → approved_date | 237 | 3 | 27 | 71 | 57% |
| handoff | approved to receipt in finance, where approved_date exists | approved_date → finance_received_date | 237 | 3 | 4 | 8 | 100% |
| finance | receipt in finance to payment | finance_received_date → paid_date | 237 | 3 | 4 | 7 | 100% |
| department | complete invoice received to receipt in finance | received_date → finance_received_date | 237 | 3 | 32 | 75 | 46% |
| total | complete invoice received to payment | received_date → paid_date | 237 | 3 | 36 | 78 | 37% |
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 237 | 3 | 46 | 93 | 19% |

## Unit E

| Stretch | Measures | From → to | n | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|
| intake | invoice date to complete invoice received | invoice_date → received_date | 194 | 7 | 7 | 17 | 98% |
| review | received to approved, where approved_date exists | received_date → approved_date | 194 | 7 | 35.5 | 107 | 42% |
| handoff | approved to receipt in finance, where approved_date exists | approved_date → finance_received_date | 194 | 7 | 4 | 10 | 100% |
| finance | receipt in finance to payment | finance_received_date → paid_date | 194 | 7 | 4 | 7 | >99% |
| department | complete invoice received to receipt in finance | received_date → finance_received_date | 194 | 7 | 42 | 109 | 32% |
| total | complete invoice received to payment | received_date → paid_date | 194 | 7 | 45 | 117 | 25% |
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 194 | 7 | 54.5 | 127 | 10% |

## Unit F

| Stretch | Measures | From → to | n | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|
| intake | invoice date to complete invoice received | invoice_date → received_date | 213 | 2 | 0 | 11 | >99% |
| review | received to approved, where approved_date exists | received_date → approved_date | 213 | 2 | 15 | 43 | 84% |
| handoff | approved to receipt in finance, where approved_date exists | approved_date → finance_received_date | 213 | 2 | 4 | 9 | 100% |
| finance | receipt in finance to payment | finance_received_date → paid_date | 213 | 2 | 4 | 7 | 100% |
| department | complete invoice received to receipt in finance | received_date → finance_received_date | 213 | 2 | 21 | 51 | 77% |
| total | complete invoice received to payment | received_date → paid_date | 213 | 2 | 24 | 54 | 69% |
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 213 | 2 | 27 | 58 | 59% |

## Unit G

| Stretch | Measures | From → to | n | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|
| intake | invoice date to complete invoice received | invoice_date → received_date | 181 | 6 | 9 | 20 | 96% |
| review | received to approved, where approved_date exists | received_date → approved_date | 181 | 6 | 49 | 164 | 27% |
| handoff | approved to receipt in finance, where approved_date exists | approved_date → finance_received_date | 181 | 6 | 4 | 8 | 100% |
| finance | receipt in finance to payment | finance_received_date → paid_date | 181 | 6 | 4 | 7 | >99% |
| department | complete invoice received to receipt in finance | received_date → finance_received_date | 181 | 6 | 55 | 169 | 20% |
| total | complete invoice received to payment | received_date → paid_date | 181 | 6 | 57 | 177 | 12% |
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 181 | 6 | 73 | 185 | 4% |

## Unit H

| Stretch | Measures | From → to | n | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|
| intake | invoice date to complete invoice received | invoice_date → received_date | 249 | 5 | 8 | 19 | 97% |
| review | received to approved, where approved_date exists | received_date → approved_date | 249 | 5 | 10 | 29 | 91% |
| handoff | approved to receipt in finance, where approved_date exists | approved_date → finance_received_date | 249 | 5 | 4 | 9 | 100% |
| finance | receipt in finance to payment | finance_received_date → paid_date | 249 | 5 | 4 | 7 | >99% |
| department | complete invoice received to receipt in finance | received_date → finance_received_date | 249 | 5 | 15 | 32 | 89% |
| total | complete invoice received to payment | received_date → paid_date | 249 | 5 | 19 | 39 | 82% |
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 249 | 5 | 29 | 54 | 54% |

Each number measures one stretch of the clock. A short stretch in finance and a long wait for the vendor can both be true in the same export, so read every number with its stretch.
