# invoice-clock measure

File: `pass-through-la-synthetic.csv` · Profile: pass_through · Export date: 2026-03-04 · Rows: 12
> SYNTHETIC MODEL DATA. No real records.
> Fictional dates illustrate late submissions, open invoices and a provider advance.
> Designed independently of the audit records. Amounts and dates are fictional.

Unit: calendar days. Left out: none.

n counts the rows measured, no date the rows without an error that lack a date the stretch needs, and left out the rows set aside above. Medians, percentiles and the 30-day share cover the measured rows only.

| Stretch | Measures | From → to | n | No date | Left out | Median | 90th percentile | Within 30 days |
|---|---|---|---:|---:|---:|---:|---:|---:|
| vendor_wait | the vendor's wait: invoice date to payment | invoice_date → paid_date | 5 | 0 | 0 | 28 | 50 | 80% |
| open_age | open invoices: invoice date to export date | invoice_date → export_date | 7 | 0 | 0 | 62 | 62 | 0% |
| provider_submission | service period end to actual provider submission | service_period_end → submitted_date | 12 | 0 | 0 | 20 | 46 | 67% |
| intermediary_review | provider submission to linked reimbursement request | submitted_date → funder_invoice_date | 11 | 0 | 0 | 2 | 2 | 100% |
| funder_wait | linked request date to funder payment | funder_invoice_date → funder_paid_date | 5 | 7 | 0 | 8 | 8 | 100% |
| intermediary_payment | linked reimbursement receipt to provider settlement | funder_paid_date → paid_date | 4 | 0 | 0 | 3 | 3 | 100% |
| submission_lateness | scheduled submission due date to actual submission, signed | submission_due_date → submitted_date | 12 | 0 | 0 | 5 | 31 | 83% |
| advance_lateness | scheduled provider advance to actual provider advance, signed | advance_due_date → advance_date | 1 | 11 | 0 | 26 | 26 | 100% |

Each number measures the named interval and its stated population. Reimbursement-specific stretches cover explicitly linked reimbursement rows. Some intervals overlap. Signed lateness is negative for an event before its deadline.
