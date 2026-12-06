# invoice-clock measure

File: `texas-model-county-synthetic.csv` · Profile: texas · Export date: 2026-11-30 · Window: 2026-06-01 to 2026-11-30 · Rows: 600
> SYNTHETIC MODEL DATA. No real records.
> A fictional Texas county that pays approved invoices in a weekly run.
> Dates, amounts, vendors and defects are invented; see scripts/make_texas_data.py.

Unit: calendar days. Left out: 4 rows with an error in `check`.

n counts the rows measured, no date the rows without an error that lack a date the stretch needs, and left out the rows set aside above. Medians, percentiles and the 30-day share cover the measured rows only.

| Stretch | Measures | From → to | n | No date | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|---:|
| intake | invoice date to complete invoice received | invoice_date → received_date | 596 | 0 | 4 | 3 | 7 | 100% |
| review | received to approved, where approved_date exists | received_date → approved_date | 593 | 3 | 4 | 11 | 26 | 95% |
| handoff | approved to receipt in finance, where approved_date exists | approved_date → finance_received_date | 593 | 3 | 4 | 2 | 4 | 100% |
| finance | receipt in finance to payment | finance_received_date → paid_date | 582 | 0 | 3 | 8 | 11 | 98% |
| department | complete invoice received to receipt in finance | received_date → finance_received_date | 593 | 3 | 4 | 13 | 28 | 93% |
| total | complete invoice received to payment | received_date → paid_date | 582 | 0 | 3 | 22 | 37 | 82% |
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 582 | 0 | 3 | 25 | 41 | 70% |
| open_age | open invoices: invoice date to export date | invoice_date → export_date | 14 | 0 | 1 | 45 | 71 | 0% |
| statutory | latest of goods received, service completed and invoice received, to payment | clock_start → paid_date | 582 | 0 | 3 | 21 | 36 | 84% |
| statutory_open | open invoices: the same start, to the export date | clock_start → export_date | 14 | 0 | 1 | 41.5 | 60 | 7% |

statutory runs from the latest of goods received, service completed and invoice received to payment; its share within 30 days is the share paid by the last on-time day when a payment is overdue on day 31 (Government Code § 2251.021(a)). The other stretches read as in the payer profile, and some overlap.
