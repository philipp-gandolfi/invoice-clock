# invoice-clock check

File: `model-city-2024h1.csv` · Profile: payer · Export date: 2024-07-15 · Window: 2024-01-01 to 2024-06-30 · Rows: 2,000
> SYNTHETIC MODEL DATA. No real records.
> A fictional city's payment export, first half of 2024. Units, vendors and amounts are invented; the defects are illustrative.

**FAIL: 43 errors on 43 rows, 15 warnings, 392 notices. 1,947 rows count in measure; 10 rows without an error have paid_date outside the reporting window and are left out.**

## Rules

| Rule | Severity | Meaning | Findings |
|---|---|---|---:|
| IC-001 | error | A required value is missing, or a value cannot be read | 13 |
| IC-002 | error | Dates run backwards, or the due date lies before the invoice date | 20 |
| IC-003 | error | A date other than the due date lies after the export date | 4 |
| IC-004 | warning | The anchor date lies outside the reporting window, or a date lies more than 730 days before it | 14 |
| IC-005 | warning | One unit has the invoice date equal to the receipt date on most rows | 1 |
| IC-006 | error | The amount is missing, unreadable, zero or negative | 2 |
| IC-007 | error | A record ID appears more than once | 4 |
| IC-008 | info | Paid after the due date | 392 |

## Errors and warnings

| Line | Record | Rule | Severity | Field | Found | Expected |
|---:|---|---|---|---|---|---|
| 39 | P-2024-00033 | IC-001 | error | finance_received_date | (empty) | an ISO date (YYYY-MM-DD) |
| 140 | P-2024-00134 | IC-002 | error | finance_received_date | 2024-01-23 is before approved_date 2024-01-27 | finance_received_date on or after approved_date |
| 217 | P-2024-00211 | IC-002 | error | finance_received_date | 2024-01-11 is before approved_date 2024-01-17 | finance_received_date on or after approved_date |
| 237 | P-2024-00231 | IC-002 | error | finance_received_date | 2024-04-26 is before approved_date 2024-05-03 | finance_received_date on or after approved_date |
| 251 | P-2024-00245 | IC-002 | error | finance_received_date | 2024-02-27 is before approved_date 2024-03-08 | finance_received_date on or after approved_date |
| 293 | P-2024-01809 | IC-007 | error | record_id | P-2024-01809 | unique; the same ID is also on line 1815 |
| 294 | P-2024-00288 | IC-006 | error | amount | 0.00 | a number greater than zero, with a dot for decimals |
| 386 | P-2024-00380 | IC-002 | error | finance_received_date | 2024-02-01 is before approved_date 2024-02-10 | finance_received_date on or after approved_date |
| 477 | P-2024-00471 | IC-001 | error | finance_received_date | (empty) | an ISO date (YYYY-MM-DD) |
| 478 | P-2024-00472 | IC-007 | error | record_id | P-2024-00472 | unique; the same ID is also on line 502 |
| 502 | P-2024-00472 | IC-007 | error | record_id | P-2024-00472 | unique; the same ID is also on line 478 |
| 538 | P-2024-00532 | IC-001 | error | received_date | 04/15/2024 | an ISO date (YYYY-MM-DD) |
| 567 | P-2024-00561 | IC-001 | error | received_date | 01/05/2024 | an ISO date (YYYY-MM-DD) |
| 662 | P-2024-00656 | IC-003 | error | paid_date | 2042-04-05 | on or before the export date 2024-07-15 |
| 671 | P-2024-00665 | IC-002 | error | finance_received_date | 2024-04-24 is before approved_date 2024-04-27 | finance_received_date on or after approved_date |
| 702 | P-2024-00696 | IC-001 | error | received_date | 12/21/2023 | an ISO date (YYYY-MM-DD) |
| 728 | P-2024-00722 | IC-002 | error | finance_received_date | 2024-06-12 is before approved_date 2024-06-18 | finance_received_date on or after approved_date |
| 782 | P-2024-00776 | IC-001 | error | finance_received_date | (empty) | an ISO date (YYYY-MM-DD) |
| 824 | P-2024-00818 | IC-001 | error | finance_received_date | (empty) | an ISO date (YYYY-MM-DD) |
| 896 | P-2024-00890 | IC-002 | error | finance_received_date | 2024-05-09 is before approved_date 2024-05-16 | finance_received_date on or after approved_date |
| 946 | P-2024-00940 | IC-002 | error | finance_received_date | 2024-06-11 is before approved_date 2024-06-19 | finance_received_date on or after approved_date |
| 1085 | P-2024-01079 | IC-002 | error | finance_received_date | 2024-05-02 is before approved_date 2024-05-06 | finance_received_date on or after approved_date |
| 1145 | P-2024-01139 | IC-002 | error | finance_received_date | 2024-03-08 is before approved_date 2024-03-16 | finance_received_date on or after approved_date |
| 1146 | P-2024-01140 | IC-002 | error | finance_received_date | 2024-01-30 is before approved_date 2024-02-05 | finance_received_date on or after approved_date |
| 1155 | P-2024-01149 | IC-002 | error | finance_received_date | 2024-06-17 is before approved_date 2024-06-21 | finance_received_date on or after approved_date |
| 1289 | P-2024-01283 | IC-001 | error | finance_received_date | (empty) | an ISO date (YYYY-MM-DD) |
| 1313 | P-2024-01307 | IC-002 | error | finance_received_date | 2024-05-07 is before approved_date 2024-05-14 | finance_received_date on or after approved_date |
| 1330 | P-2024-01324 | IC-003 | error | paid_date | 2042-01-05 | on or before the export date 2024-07-15 |
| 1398 | P-2024-01392 | IC-002 | error | finance_received_date | 2024-02-16 is before approved_date 2024-02-23 | finance_received_date on or after approved_date |
| 1411 | P-2024-01405 | IC-001 | error | finance_received_date | (empty) | an ISO date (YYYY-MM-DD) |
| 1412 | P-2024-01406 | IC-001 | error | finance_received_date | (empty) | an ISO date (YYYY-MM-DD) |
| 1484 | P-2024-01478 | IC-001 | error | finance_received_date | (empty) | an ISO date (YYYY-MM-DD) |
| 1493 | P-2024-01487 | IC-003 | error | paid_date | 2042-02-02 | on or before the export date 2024-07-15 |
| 1532 | P-2024-01526 | IC-001 | error | finance_received_date | (empty) | an ISO date (YYYY-MM-DD) |
| 1559 | P-2024-01553 | IC-001 | error | finance_received_date | (empty) | an ISO date (YYYY-MM-DD) |
| 1580 | P-2024-01574 | IC-003 | error | paid_date | 2042-05-09 | on or before the export date 2024-07-15 |
| 1588 | P-2024-01582 | IC-002 | error | finance_received_date | 2024-04-05 is before approved_date 2024-04-11 | finance_received_date on or after approved_date |
| 1613 | P-2024-01607 | IC-002 | error | finance_received_date | 2024-05-01 is before approved_date 2024-05-06 | finance_received_date on or after approved_date |
| 1735 | P-2024-01729 | IC-002 | error | finance_received_date | 2024-06-13 is before approved_date 2024-06-24 | finance_received_date on or after approved_date |
| 1760 | P-2024-01754 | IC-002 | error | finance_received_date | 2024-01-16 is before approved_date 2024-01-24 | finance_received_date on or after approved_date |
| 1770 | P-2024-01764 | IC-002 | error | finance_received_date | 2024-06-25 is before approved_date 2024-07-02 | finance_received_date on or after approved_date |
| 1815 | P-2024-01809 | IC-007 | error | record_id | P-2024-01809 | unique; the same ID is also on line 293 |
| 1975 | P-2024-01969 | IC-006 | error | amount | 0.00 | a number greater than zero, with a dot for decimals |
| 122 | P-2024-00116 | IC-004 | warning | paid_date | 2024-07-02 | within the reporting window 2024-01-01 to 2024-06-30 |
| 207 | P-2024-00201 | IC-004 | warning | paid_date | 2024-07-07 | within the reporting window 2024-01-01 to 2024-06-30 |
| 428 | P-2024-00422 | IC-004 | warning | paid_date | 2024-07-12 | within the reporting window 2024-01-01 to 2024-06-30 |
| 615 | P-2024-00609 | IC-004 | warning | paid_date | 2024-07-01 | within the reporting window 2024-01-01 to 2024-06-30 |
| 637 | P-2024-00631 | IC-004 | warning | paid_date | 2024-07-04 | within the reporting window 2024-01-01 to 2024-06-30 |
| 662 | P-2024-00656 | IC-004 | warning | paid_date | 2042-04-05 | within the reporting window 2024-01-01 to 2024-06-30 |
| 1330 | P-2024-01324 | IC-004 | warning | paid_date | 2042-01-05 | within the reporting window 2024-01-01 to 2024-06-30 |
| 1493 | P-2024-01487 | IC-004 | warning | paid_date | 2042-02-02 | within the reporting window 2024-01-01 to 2024-06-30 |
| 1580 | P-2024-01574 | IC-004 | warning | paid_date | 2042-05-09 | within the reporting window 2024-01-01 to 2024-06-30 |
| 1611 | P-2024-01605 | IC-004 | warning | paid_date | 2024-07-06 | within the reporting window 2024-01-01 to 2024-06-30 |
| 1641 | P-2024-01635 | IC-004 | warning | paid_date | 2024-07-10 | within the reporting window 2024-01-01 to 2024-06-30 |
| 1698 | P-2024-01692 | IC-004 | warning | paid_date | 2024-07-09 | within the reporting window 2024-01-01 to 2024-06-30 |
| 1812 | P-2024-01806 | IC-004 | warning | paid_date | 2024-07-04 | within the reporting window 2024-01-01 to 2024-06-30 |
| 1864 | P-2024-01858 | IC-004 | warning | paid_date | 2024-07-08 | within the reporting window 2024-01-01 to 2024-06-30 |
| file |  | IC-005 | warning | invoice_date | Unit F: equals received_date on 152 of 213 usable rows (71%) | at most 50% of a unit's usable rows; confirm whether same-day receipt is expected |

## Notices (first 10 of 392)

| Line | Record | Rule | Severity | Field | Found | Expected |
|---:|---|---|---|---|---|---|
| 7 | P-2024-00001 | IC-008 | info | paid_date | 12 days after due_date 2024-02-29 | on or before due_date |
| 16 | P-2024-00010 | IC-008 | info | paid_date | 12 days after due_date 2023-12-20 | on or before due_date |
| 30 | P-2024-00024 | IC-008 | info | paid_date | 37 days after due_date 2024-05-08 | on or before due_date |
| 42 | P-2024-00036 | IC-008 | info | paid_date | 27 days after due_date 2024-01-26 | on or before due_date |
| 55 | P-2024-00049 | IC-008 | info | paid_date | 23 days after due_date 2024-05-19 | on or before due_date |
| 57 | P-2024-00051 | IC-008 | info | paid_date | 1 days after due_date 2024-04-17 | on or before due_date |
| 61 | P-2024-00055 | IC-008 | info | paid_date | 12 days after due_date 2024-05-26 | on or before due_date |
| 70 | P-2024-00064 | IC-008 | info | paid_date | 14 days after due_date 2024-03-18 | on or before due_date |
| 72 | P-2024-00066 | IC-008 | info | paid_date | 151 days after due_date 2023-09-18 | on or before due_date |
| 77 | P-2024-00071 | IC-008 | info | paid_date | 18 days after due_date 2024-03-01 | on or before due_date |
