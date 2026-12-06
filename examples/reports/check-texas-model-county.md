# invoice-clock check

File: `texas-model-county-synthetic.csv` · Profile: texas · Export date: 2026-11-30 · Window: 2026-06-01 to 2026-11-30 · Rows: 600
> SYNTHETIC MODEL DATA. No real records.
> A fictional Texas county that pays approved invoices in a weekly run.
> Dates, amounts, vendors and defects are invented; see scripts/make_texas_data.py.

**FAIL: 4 errors on 4 rows, 1 warning, 234 notices. 596 rows count in measure.**

## Rules

| Rule | Severity | Meaning | Findings |
|---|---|---|---:|
| IC-001 | error | A required value is missing, or a value cannot be read | 1 |
| IC-002 | error | Dates run backwards, or the due date lies before the invoice date | 0 |
| IC-003 | error | A date other than the due date lies after the export date | 0 |
| IC-004 | warning | The anchor date lies outside the reporting window, or a date lies more than 730 days before it | 0 |
| IC-005 | warning | One unit has the invoice date equal to the receipt date on most rows | 0 |
| IC-006 | error | The amount is missing, unreadable, zero or negative | 0 |
| IC-007 | error | A record ID appears more than once | 2 |
| IC-008 | info | Paid after the due date | 0 |
| IC-020 | error | The dispute notice predates the invoice receipt | 1 |
| IC-021 | warning | Payment predates the recorded goods receipt or service completion | 1 |
| IC-022 | info | No goods receipt or service completion is recorded; the clock starts at invoice receipt | 111 |
| IC-023 | info | Paid after the statutory period | 80 |
| IC-024 | info | Open past the statutory period on the export date | 9 |
| IC-025 | info | A dispute notice is recorded; interest depends on how the dispute is resolved | 18 |
| IC-026 | info | The dispute notice came more than 21 days after invoice receipt | 1 |
| IC-027 | warning | No interest rate is on file for the fiscal year in which the payment became overdue | 0 |
| IC-028 | info | Recorded interest differs from the computed statutory interest | 15 |

## Errors and warnings

| Line | Record | Rule | Severity | Field | Found | Expected |
|---:|---|---|---|---|---|---|
| 44 | TX-2026-00037 | IC-020 | error | dispute_notice_date | 2026-10-23 is before received_date 2026-10-27 | on or after received_date |
| 157 | TX-2026-00150 | IC-001 | error | received_date | 10/27/2026 | an ISO date (YYYY-MM-DD) |
| 217 | TX-2026-00210 | IC-007 | error | record_id | TX-2026-00210 | unique; the same ID is also on line 218 |
| 218 | TX-2026-00210 | IC-007 | error | record_id | TX-2026-00210 | unique; the same ID is also on line 217 |
| 95 | TX-2026-00088 | IC-021 | warning | paid_date | 2026-09-10 is before goods_received_date 2026-09-13 | payment after delivery or completion, or a note on an advance payment |

## Notices (first 10 of 234)

| Line | Record | Rule | Severity | Field | Found | Expected |
|---:|---|---|---|---|---|---|
| 10 | TX-2026-00003 | IC-022 | info | goods_received_date | (empty) | goods_received_date or service_completed_date when either came after the invoice |
| 13 | TX-2026-00006 | IC-022 | info | goods_received_date | (empty) | goods_received_date or service_completed_date when either came after the invoice |
| 14 | TX-2026-00007 | IC-022 | info | goods_received_date | (empty) | goods_received_date or service_completed_date when either came after the invoice |
| 14 | TX-2026-00007 | IC-024 | info | paid_date | open 4 days past the last on-time day 2026-11-26 on 2026-11-30; received_date 2026-10-27 starts the clock | paid by 2026-11-26 (overdue on day 31, § 2251.021) |
| 15 | TX-2026-00008 | IC-022 | info | goods_received_date | (empty) | goods_received_date or service_completed_date when either came after the invoice |
| 18 | TX-2026-00011 | IC-024 | info | paid_date | open 30 days past the last on-time day 2026-10-31 on 2026-11-30; goods_received_date 2026-10-01 starts the clock | paid by 2026-10-31 (overdue on day 31, § 2251.021) |
| 20 | TX-2026-00013 | IC-023 | info | paid_date | 20 days after the last on-time day 2026-09-11; received_date 2026-08-12 starts the clock | paid by 2026-09-11 (overdue on day 31, § 2251.021) |
| 20 | TX-2026-00013 | IC-028 | info | interest_paid | recorded 16.85, computed 16.05 | 16.05: 20 days at 7.75% on 3779.33 |
| 21 | TX-2026-00014 | IC-023 | info | paid_date | 14 days after the last on-time day 2026-10-29; goods_received_date 2026-09-29 starts the clock | paid by 2026-10-29 (overdue on day 31, § 2251.021) |
| 24 | TX-2026-00017 | IC-022 | info | goods_received_date | (empty) | goods_received_date or service_completed_date when either came after the invoice |
