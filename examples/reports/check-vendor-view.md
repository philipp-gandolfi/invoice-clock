# invoice-clock check

File: `vendor-view.csv` · Profile: vendor · Export date: 2024-07-15 · Window: 2024-01-01 to 2024-06-30 · Rows: 24
> SYNTHETIC MODEL DATA. No real records.
> One fictional small contractor's own invoices to two units, paid and open.

**PASS: no errors, 0 warnings, 6 notices. All 24 rows count in measure.**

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
| IC-008 | info | Paid after the due date | 6 |

## Errors and warnings

None.

## Notices

| Line | Record | Rule | Severity | Field | Found | Expected |
|---:|---|---|---|---|---|---|
| 7 | A-001 | IC-008 | info | paid_date | 4 days after due_date 2024-03-08 | on or before due_date |
| 9 | A-003 | IC-008 | info | paid_date | 13 days after due_date 2024-03-22 | on or before due_date |
| 12 | A-006 | IC-008 | info | paid_date | 1 days after due_date 2024-04-15 | on or before due_date |
| 15 | A-009 | IC-008 | info | paid_date | 34 days after due_date 2024-05-04 | on or before due_date |
| 16 | A-010 | IC-008 | info | paid_date | 35 days after due_date 2024-05-13 | on or before due_date |
| 19 | A-013 | IC-008 | info | paid_date | 3 days after due_date 2024-06-03 | on or before due_date |
