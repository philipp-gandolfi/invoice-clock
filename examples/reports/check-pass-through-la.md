# invoice-clock check

File: `pass-through-la-synthetic.csv` · Profile: pass_through · Export date: 2026-03-04 · Rows: 12
> SYNTHETIC MODEL DATA. No real records.
> Fictional dates illustrate late submissions, open invoices and a provider advance.
> Designed independently of the audit records. Amounts and dates are fictional.

**PASS: no errors, 0 warnings, 11 notices. 12 rows count in measure.**

Not applied: IC-004 (the file has no reporting window).

## Rules

| Rule | Severity | Meaning | Findings |
|---|---|---|---:|
| IC-001 | error | A required value is missing, or a value cannot be read | 0 |
| IC-002 | error | Dates run backwards, or the due date lies before the invoice date | 0 |
| IC-003 | error | A date other than the due date lies after the export date | 0 |
| IC-004 | warning | The anchor date lies outside the reporting window, or a date lies more than 730 days before it | 0 |
| IC-005 | warning | One unit has the invoice date equal to the receipt date on most rows | 0 |
| IC-006 | error | The amount is missing, unreadable, zero or negative | 0 |
| IC-007 | error | A record ID appears more than once | 0 |
| IC-008 | info | Paid after the due date | 0 |
| IC-009 | error | The provider submitted before the service period ended | 0 |
| IC-010 | error | Funder payment predates the funding request | 0 |
| IC-011 | error | Funding dates need a funder ID | 0 |
| IC-012 | error | Reimbursement is out of order on a linked invoice | 0 |
| IC-013 | error | A provider advance follows settlement or conflicts with reimbursement | 0 |
| IC-014 | info | Provider submission is after its scheduled due date | 10 |
| IC-015 | info | Provider advance is after its scheduled due date | 1 |

## Errors and warnings

None.

## Notices (first 10 of 11)

| Line | Record | Rule | Severity | Field | Found | Expected |
|---:|---|---|---|---|---|---|
| 9 | SYNTHETIC-LA-003 | IC-014 | info | submitted_date | 1 calendar days after submission_due_date 2026-01-15 | by submission_due_date |
| 10 | SYNTHETIC-LA-004 | IC-014 | info | submitted_date | 2 calendar days after submission_due_date 2026-01-15 | by submission_due_date |
| 11 | SYNTHETIC-LA-005 | IC-014 | info | submitted_date | 3 calendar days after submission_due_date 2026-01-15 | by submission_due_date |
| 11 | SYNTHETIC-LA-005 | IC-015 | info | advance_date | 26 calendar days after advance_due_date 2025-12-25 | by advance_due_date |
| 12 | SYNTHETIC-LA-006 | IC-014 | info | submitted_date | 4 calendar days after submission_due_date 2026-01-15 | by submission_due_date |
| 13 | SYNTHETIC-LA-007 | IC-014 | info | submitted_date | 6 calendar days after submission_due_date 2026-01-15 | by submission_due_date |
| 14 | SYNTHETIC-LA-008 | IC-014 | info | submitted_date | 10 calendar days after submission_due_date 2026-01-15 | by submission_due_date |
| 15 | SYNTHETIC-LA-009 | IC-014 | info | submitted_date | 16 calendar days after submission_due_date 2026-01-15 | by submission_due_date |
| 16 | SYNTHETIC-LA-010 | IC-014 | info | submitted_date | 18 calendar days after submission_due_date 2026-01-15 | by submission_due_date |
| 17 | SYNTHETIC-LA-011 | IC-014 | info | submitted_date | 31 calendar days after submission_due_date 2026-01-15 | by submission_due_date |
