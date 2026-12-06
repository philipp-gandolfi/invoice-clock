# invoice-clock calendar

File: `harris-county-payment-calendar-2027.csv` · Runs: 21 · Receipt cutoff: `cutoff_date` · Payment: `court_date` · Overdue on day 31
> PUBLIC SOURCE EXTRACT. Not a synthetic file: every date is copied from a published county schedule.
> Harris County Auditor's Office, Accounts Payable Department: schedule of deadlines for calendar year 2027 (Harris County and Flood Control ledgers) and 2027 EFT settlement schedule, version dated 10/12/2026.
> Source: https://auditor.harriscountytx.gov/Portals/auditor/documents/CY%202027%20Court%20Schedule%20AP%20Deadlines%20Settlement%20Schedule.pdf (read 2026-12-06).
> court_date: Commissioners Court date on which invoices are presented for payment. cutoff_date: construction contract estimates and all other invoices due to the Auditor's Office Accounts Payable by 4:30 p.m. receipt_cutoff_date: receipts created in STARS and invoices approved through the Auto Invoicing Project routed to Accounts Payable. payment_date: EFT payment settlement date.

**6 of 20 gaps between runs hold receipt days whose earliest scheduled payment falls on or after day 31: 39 receipt days in all. The longest wait the calendar sets is 54 days, for an invoice received on 2027-07-24 and paid by the run of court 2027-09-16 (court_date 2027-09-16).**

| Received from | Received to (cutoff) | Run | court_date | Longest wait, days | Shortest wait, days | Receipt days on or after day 31 |
|---|---|---|---|---:|---:|---:|
| 2027-01-05 | 2027-01-15 | court 2027-01-28 | 2027-01-28 | 23 | 13 | 0 |
| 2027-01-16 | 2027-01-29 | court 2027-02-11 | 2027-02-11 | 26 | 13 | 0 |
| 2027-01-30 | 2027-02-12 | court 2027-02-25 | 2027-02-25 | 26 | 13 | 0 |
| 2027-02-13 | 2027-03-05 | court 2027-03-18 | 2027-03-18 | 33 | 13 | 3 (2027-02-13 to 2027-02-15) |
| 2027-03-06 | 2027-03-19 | court 2027-04-01 | 2027-04-01 | 26 | 13 | 0 |
| 2027-03-20 | 2027-04-02 | court 2027-04-15 | 2027-04-15 | 26 | 13 | 0 |
| 2027-04-03 | 2027-04-23 | court 2027-05-06 | 2027-05-06 | 33 | 13 | 3 (2027-04-03 to 2027-04-05) |
| 2027-04-24 | 2027-05-07 | court 2027-05-20 | 2027-05-20 | 26 | 13 | 0 |
| 2027-05-08 | 2027-05-21 | court 2027-06-03 | 2027-06-03 | 26 | 13 | 0 |
| 2027-05-22 | 2027-05-28 | court 2027-06-10 | 2027-06-10 | 19 | 13 | 0 |
| 2027-05-29 | 2027-06-21 | court 2027-07-01 | 2027-07-01 | 33 | 10 | 3 (2027-05-29 to 2027-05-31) |
| 2027-06-22 | 2027-07-14 | court 2027-07-27 | 2027-07-27 | 35 | 13 | 5 (2027-06-22 to 2027-06-26) |
| 2027-07-15 | 2027-07-23 | court 2027-08-05 | 2027-08-05 | 21 | 13 | 0 |
| 2027-07-24 | 2027-09-03 | court 2027-09-16 | 2027-09-16 | 54 | 13 | 24 (2027-07-24 to 2027-08-16) |
| 2027-09-04 | 2027-09-22 | court 2027-10-05 | 2027-10-05 | 31 | 13 | 1 (2027-09-04 to 2027-09-04) |
| 2027-09-23 | 2027-10-08 | court 2027-10-21 | 2027-10-21 | 28 | 13 | 0 |
| 2027-10-09 | 2027-10-22 | court 2027-11-04 | 2027-11-04 | 26 | 13 | 0 |
| 2027-10-23 | 2027-11-05 | court 2027-11-18 | 2027-11-18 | 26 | 13 | 0 |
| 2027-11-06 | 2027-11-19 | court 2027-12-02 | 2027-12-02 | 26 | 13 | 0 |
| 2027-11-20 | 2027-12-03 | court 2027-12-16 | 2027-12-16 | 26 | 13 | 0 |

The calendar shows scheduled runs only. Every calendar day counts as a possible receipt day, and each wait runs from that day to the payment column, assuming the goods or service came first and the invoice was complete. Off-cycle payments, review time and disputes are not in the calendar. Receipts before the first cutoff and after the last are outside it.
