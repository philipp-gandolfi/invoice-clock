# invoice-clock measure

File: `vendor-view.csv` · Profile: vendor · Export date: 2024-07-15 · Window: 2024-01-01 to 2024-06-30 · Rows: 24
> SYNTHETIC MODEL DATA. No real records.
> One fictional small contractor's own invoices to two units, paid and open.

Unit: calendar days. Left out: none.

n counts the rows measured, no date the rows without an error that lack a date the stretch needs, and left out the rows set aside above. Medians, percentiles and the 30-day share cover the measured rows only.

| Stretch | Measures | From → to | n | No date | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|---:|
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 19 | 0 | 0 | 48 | 94 | 16% |
| open_age | open invoices: invoice date to export date | invoice_date → export_date | 5 | 0 | 0 | 48 | 91 | 20% |

Each number measures one stretch of the clock. A short stretch in finance and a long wait for the vendor can both be true in the same export, so read every number with its stretch.
