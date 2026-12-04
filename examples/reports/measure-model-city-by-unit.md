# invoice-clock measure

File: `model-city-2024h1.csv` · Profile: payer · Export date: 2024-07-15 · Window: 2024-01-01 to 2024-06-30 · Rows: 2,000
> SYNTHETIC MODEL DATA. No real records.
> A fictional city's payment export, first half of 2024. Units, vendors and amounts are invented; the defects are illustrative.

Unit: calendar days. Left out: 43 rows with an error in `check`; 10 rows with paid_date outside the reporting window.

n counts the rows measured, no date the rows without an error that lack a date the stretch needs, and left out the rows set aside above. Medians, percentiles and the 30-day share cover the measured rows only.

| Stretch | Measures | From → to | n | No date | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|---:|
| intake | invoice date to complete invoice received | invoice_date → received_date | 1,947 | 0 | 53 | 7 | 19 | 97% |
| review | received to approved, where approved_date exists | received_date → approved_date | 1,947 | 0 | 53 | 16 | 61 | 74% |
| handoff | approved to receipt in finance, where approved_date exists | approved_date → finance_received_date | 1,947 | 0 | 53 | 4 | 8 | 100% |
| finance | receipt in finance to payment | finance_received_date → paid_date | 1,947 | 0 | 53 | 4 | 7 | 100% |
| department | complete invoice received to receipt in finance | received_date → finance_received_date | 1,947 | 0 | 53 | 21 | 66 | 67% |
| total | complete invoice received to payment | received_date → paid_date | 1,947 | 0 | 53 | 25 | 70 | 60% |
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 1,947 | 0 | 53 | 36 | 83 | 39% |

## Unit A

| Stretch | Measures | From → to | n | No date | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|---:|
| intake | invoice date to complete invoice received | invoice_date → received_date | 342 | 0 | 6 | 9 | 20 | 96% |
| review | received to approved, where approved_date exists | received_date → approved_date | 342 | 0 | 6 | 9 | 24 | 94% |
| handoff | approved to receipt in finance, where approved_date exists | approved_date → finance_received_date | 342 | 0 | 6 | 4 | 8 | 100% |
| finance | receipt in finance to payment | finance_received_date → paid_date | 342 | 0 | 6 | 4 | 7 | 100% |
| department | complete invoice received to receipt in finance | received_date → finance_received_date | 342 | 0 | 6 | 14 | 30 | 91% |
| total | complete invoice received to payment | received_date → paid_date | 342 | 0 | 6 | 18 | 35 | 86% |
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 342 | 0 | 6 | 28 | 50 | 59% |

## Unit B

| Stretch | Measures | From → to | n | No date | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|---:|
| intake | invoice date to complete invoice received | invoice_date → received_date | 261 | 0 | 11 | 8 | 19 | 97% |
| review | received to approved, where approved_date exists | received_date → approved_date | 261 | 0 | 11 | 12 | 26 | 93% |
| handoff | approved to receipt in finance, where approved_date exists | approved_date → finance_received_date | 261 | 0 | 11 | 4 | 8 | 100% |
| finance | receipt in finance to payment | finance_received_date → paid_date | 261 | 0 | 11 | 4 | 7 | 100% |
| department | complete invoice received to receipt in finance | received_date → finance_received_date | 261 | 0 | 11 | 17 | 34 | 85% |
| total | complete invoice received to payment | received_date → paid_date | 261 | 0 | 11 | 21 | 39 | 78% |
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 261 | 0 | 11 | 31 | 49 | 47% |

## Unit C

| Stretch | Measures | From → to | n | No date | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|---:|
| intake | invoice date to complete invoice received | invoice_date → received_date | 276 | 0 | 7 | 7 | 20 | 96% |
| review | received to approved, where approved_date exists | received_date → approved_date | 276 | 0 | 7 | 17 | 45 | 77% |
| handoff | approved to receipt in finance, where approved_date exists | approved_date → finance_received_date | 276 | 0 | 7 | 4 | 8 | 100% |
| finance | receipt in finance to payment | finance_received_date → paid_date | 276 | 0 | 7 | 3 | 7 | 100% |
| department | complete invoice received to receipt in finance | received_date → finance_received_date | 276 | 0 | 7 | 22 | 50 | 68% |
| total | complete invoice received to payment | received_date → paid_date | 276 | 0 | 7 | 25 | 54 | 61% |
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 276 | 0 | 7 | 35 | 65 | 40% |

## Unit D

| Stretch | Measures | From → to | n | No date | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|---:|
| intake | invoice date to complete invoice received | invoice_date → received_date | 237 | 0 | 3 | 8 | 19 | 98% |
| review | received to approved, where approved_date exists | received_date → approved_date | 237 | 0 | 3 | 27 | 71 | 57% |
| handoff | approved to receipt in finance, where approved_date exists | approved_date → finance_received_date | 237 | 0 | 3 | 4 | 8 | 100% |
| finance | receipt in finance to payment | finance_received_date → paid_date | 237 | 0 | 3 | 4 | 7 | 100% |
| department | complete invoice received to receipt in finance | received_date → finance_received_date | 237 | 0 | 3 | 32 | 75 | 46% |
| total | complete invoice received to payment | received_date → paid_date | 237 | 0 | 3 | 36 | 78 | 37% |
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 237 | 0 | 3 | 46 | 93 | 19% |

## Unit E

| Stretch | Measures | From → to | n | No date | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|---:|
| intake | invoice date to complete invoice received | invoice_date → received_date | 193 | 0 | 8 | 7 | 17 | 98% |
| review | received to approved, where approved_date exists | received_date → approved_date | 193 | 0 | 8 | 35 | 107 | 42% |
| handoff | approved to receipt in finance, where approved_date exists | approved_date → finance_received_date | 193 | 0 | 8 | 4 | 10 | 100% |
| finance | receipt in finance to payment | finance_received_date → paid_date | 193 | 0 | 8 | 4 | 7 | 100% |
| department | complete invoice received to receipt in finance | received_date → finance_received_date | 193 | 0 | 8 | 42 | 109 | 32% |
| total | complete invoice received to payment | received_date → paid_date | 193 | 0 | 8 | 45 | 117 | 25% |
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 193 | 0 | 8 | 54 | 126 | 10% |

## Unit F

| Stretch | Measures | From → to | n | No date | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|---:|
| intake | invoice date to complete invoice received | invoice_date → received_date | 213 | 0 | 2 | 0 | 11 | >99% |
| review | received to approved, where approved_date exists | received_date → approved_date | 213 | 0 | 2 | 15 | 43 | 84% |
| handoff | approved to receipt in finance, where approved_date exists | approved_date → finance_received_date | 213 | 0 | 2 | 4 | 9 | 100% |
| finance | receipt in finance to payment | finance_received_date → paid_date | 213 | 0 | 2 | 4 | 7 | 100% |
| department | complete invoice received to receipt in finance | received_date → finance_received_date | 213 | 0 | 2 | 21 | 51 | 77% |
| total | complete invoice received to payment | received_date → paid_date | 213 | 0 | 2 | 24 | 54 | 69% |
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 213 | 0 | 2 | 27 | 58 | 59% |

## Unit G

| Stretch | Measures | From → to | n | No date | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|---:|
| intake | invoice date to complete invoice received | invoice_date → received_date | 180 | 0 | 7 | 9 | 20 | 96% |
| review | received to approved, where approved_date exists | received_date → approved_date | 180 | 0 | 7 | 49 | 164 | 27% |
| handoff | approved to receipt in finance, where approved_date exists | approved_date → finance_received_date | 180 | 0 | 7 | 4 | 8 | 100% |
| finance | receipt in finance to payment | finance_received_date → paid_date | 180 | 0 | 7 | 3.5 | 7 | 100% |
| department | complete invoice received to receipt in finance | received_date → finance_received_date | 180 | 0 | 7 | 55 | 169 | 20% |
| total | complete invoice received to payment | received_date → paid_date | 180 | 0 | 7 | 57 | 171 | 12% |
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 180 | 0 | 7 | 73 | 180 | 4% |

## Unit H

| Stretch | Measures | From → to | n | No date | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|---:|
| intake | invoice date to complete invoice received | invoice_date → received_date | 245 | 0 | 9 | 8 | 19 | 97% |
| review | received to approved, where approved_date exists | received_date → approved_date | 245 | 0 | 9 | 10 | 29 | 91% |
| handoff | approved to receipt in finance, where approved_date exists | approved_date → finance_received_date | 245 | 0 | 9 | 4 | 9 | 100% |
| finance | receipt in finance to payment | finance_received_date → paid_date | 245 | 0 | 9 | 4 | 7 | 100% |
| department | complete invoice received to receipt in finance | received_date → finance_received_date | 245 | 0 | 9 | 15 | 32 | 89% |
| total | complete invoice received to payment | received_date → paid_date | 245 | 0 | 9 | 19 | 36 | 83% |
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 245 | 0 | 9 | 29 | 53 | 54% |

Each number measures one stretch of the clock. A short stretch in finance and a long wait for the vendor can both be true in the same export, so read every number with its stretch.
