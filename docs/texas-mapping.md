# Texas field mapping

Independent open-source project. Not affiliated with or endorsed by the State of Texas, Harris County, the City of Houston or any of their offices.

This page maps the dates the `texas` profile reads to the words of Texas Government Code chapter 2251, of the City of Houston's payment procedure and of Harris County's guidance for vendors. It is a reading for measurement, not legal advice. Each bracketed ID leads to the [claims ledger](../case-studies/houston-2026/claims-ledger.md).

## The three dates that start the clock

| Field | Statute | City of Houston, AP 4-11 | Harris County, vendor FAQ |
|---|---|---|---|
| `goods_received_date` | the entity receives the goods, § 2251.021(a)(1) | receipt of goods, recorded within three working days | receipt of the goods or services |
| `service_completed_date` | the performance of the service is completed, § 2251.021(a)(2) | receipt of services | receipt of the goods or services |
| `received_date` | the entity receives the invoice, § 2251.021(a)(3) | receipt of invoice | receipt of a valid invoice by the Auditor's Office |

The clock starts at the latest date present. A payment is overdue on the 31st day after it, or on the 46th day for a governing body that meets once a month or less (`--overdue-day 46`). The city's procedure uses the same "whichever is later" rule with a 30-day term, and the county's guidance describes the same start. [TX-001] [TX-009] [TX-013]

Record both delivery dates when they exist. A row with neither is marked with `IC-022`, because the clock may then start too early. [TX-019]

## A returned or disputed invoice

The county returns an invoice that lacks a required element and calculates a new due date when the corrected invoice arrives. For that invoice, `received_date` is the day the corrected invoice arrived. The city's procedure asks staff to process or return an invoice within five business days of receipt. [TX-013] [TX-017]

`dispute_notice_date` records the day the payer told the vendor about an error or a disputed amount. The statute asks for that notice within 21 days after the invoice is received, and makes interest on a disputed invoice depend on how the dispute ends. The profile reports such a row (`IC-025`, and `IC-026` after 21 days) and leaves it out of the interest total. Harris County's guidance also describes pauses for missing details and grant reviews; the profile does not record them, so a measured wait includes them. [TX-003] [TX-009]

## Payment and interest

| Field | Statute | City of Houston, AP 4-11 | Harris County, vendor FAQ |
|---|---|---|---|
| `paid_date` | the payment is mailed or electronically transmitted, § 2251.025 | payment function in the Controller's Office | electronic settlement or check date |
| `interest_paid` | the political subdivision computes interest and pays it with the principal, § 2251.027 | interest at the rate set by chapter 2251 | computed automatically, (days late ÷ 365) × rate × amount |

Use the day the payment left the payer. Where only a settlement date is available, the measured wait can be a few days longer than the statute's. [TX-002] [TX-010]

The rate is the one for the state fiscal year, Sept. 1 to Aug. 31, in which the payment became overdue. The built-in table holds the rates the Texas Comptroller published: 9.25% for fiscal 2024, 9.50% for 2025, 8.5% for 2026 and 7.75% for 2027. `--rates FILE` adds a later year. [TX-002] [TX-004]

## The stretches in between

`approved_date` is the department's approval and `finance_received_date` the day the office that pays received the approved invoice: the Controller's Office in the city, the Auditor's Accounts Payable in the county. With both dates, `measure` reports the time before the hand-off and the time after it as separate stretches, next to the statutory stretch. [TX-013] [TX-019]

## A payment calendar

A payer that pays in scheduled runs can test its calendar with `invoice-clock calendar`: one row per run, with `cutoff_date`, the last receipt day the run takes, and `payment_date`, the day it pays. [Harris County's 2027 schedule](../examples/public/harris-county-payment-calendar-2027.csv) is the public example. [TX-010] [TX-011]
