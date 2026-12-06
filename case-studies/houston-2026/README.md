# The 31st day

Independent open-source project. Not affiliated with or endorsed by the State of Texas, Harris County, the City of Houston or any of their offices.

*A case study for invoice-clock, checked Dec. 6, 2026. Each bracketed ID leads to the [claims ledger](claims-ledger.md).*

In Texas, an unpaid invoice has a deadline written into state law. A payment by a state agency, city or county is generally overdue on the 31st day after the latest of three dates: the day the goods arrive, the day the service is finished and the day the invoice is received. From that day on, interest runs until the payment is mailed or sent. [TX-001] [TX-002]

The rate is fixed for each state fiscal year. The Texas Comptroller published 8.5% for the year that ended Aug. 31 and 7.75% for the year that began the next day. [TX-004]

That gives Houston and Harris County a sharper question than most governments have: not only how long payment takes, but on which day each invoice reached its deadline and who held it at that moment.

## The county measured first

In 2022, Harris County's Analyst's Office reviewed more than 1.2 million vendor invoices paid from fiscal 2017 through 2022 and found 90.6% paid on time. It proposed training, stronger internal controls, a policy for applying interest and better use of invoice data. [TX-005] [TX-006]

Two years later, the County Administrator told Commissioners Court that the share of invoices cleared in under 30 days had risen from 75% to 86%, news reports of the meeting said. In January 2026, the court approved a Prompt Pay Project as part of its procure-to-pay work. [TX-007] [TX-008]

The county's guidance for vendors, updated in 2026, explains its clock in plain terms. The clock starts on the later of receipt of the goods or services and receipt of a valid invoice. It pauses for missing invoice details, grant reviews or disputes. Interest is added automatically, and the formula is printed on the page. [TX-009]

The county has built tools around that clock: its Auditor's vendor payment dashboards and an automated invoicing project have won awards. [TX-018]

## The calendar sets a floor

One part of the county's clock is fixed in advance. Harris County presents invoices for payment at Commissioners Court. The Auditor's Accounts Payable schedule for 2027 lists 21 court dates. Invoices are due 10 to 13 days before each court date, and electronic payments settle two to five days after it. [TX-010]

invoice-clock reads that schedule the way a vendor would. For every day an invoice could arrive, it finds the next court date that can take it and counts the days to settlement. Most gaps between court dates fit inside 30 days. Eight of the 20 gaps do not: for 63 possible receipt days in 2027, the earliest scheduled settlement falls on or after the 31st day, before any review has begun. Counted only to the court date, it is six gaps and 39 days. [TX-011]

The longest gap follows the summer cutoff. The schedule lists no payment court between Aug. 5 and Sept. 16, a period when year-end work restricts some system access. An invoice that arrives just after the July 23 cutoff next meets a court on Sept. 16 and settles on Sept. 20, up to 58 days later. [TX-011] [TX-012]

None of this is a finding about any invoice. It is arithmetic on a published calendar, and it shows where an added run or an off-cycle payment would recover the most days.

## The city asked a different question

The City of Houston publishes daily disbursement records. Its own procedure sets interim steps: an invoice is processed for payment or returned within five business days of receipt, and the receipt of goods or services is recorded within three working days. The same procedure describes early-payment discounts and assigns the payment itself to the Controller's Office. [TX-016] [TX-013]

In 2023, the Houston Chronicle reported, based on controller data, that the city had paid about $1.1 million in late fees since 2016. The controller's spokesman said it was unclear whether the time was spent in the controller's office or in departments, and that an extensive audit would be needed to tell. [TX-014]

The current controller's audit plan includes a vendor master data review and a city-wide Texas Prompt Payment audit, which was in field work in November. [TX-015]

## Labeled stretches answer it

invoice-clock's `texas` profile reads one row per invoice: the three statutory dates, the department's approval, the hand-off to the paying office and the payment. Each stretch is reported on its own, so the time before the hand-off and the time after it cannot blur into one number. The profile marks invoices paid after the statutory period, prices each at the rate of the year in which it became overdue and compares that amount with any interest the payer recorded. [TX-001] [TX-002] [TX-019]

For a city that asks where the time went, that is the answer in a form an auditor can check line by line. For a county that already pays interest automatically, it is an independent second count. [TX-009] [TX-013]

## The limits

The tool reads the statute for measurement only. It does not decide whether a dispute is bona fide or whether interest is owed. A row with a dispute notice is reported and kept out of the interest total. [TX-003] [TX-019]

The public records reviewed here include no invoice-level export with all three statutory dates, so the demonstration file is SYNTHETIC. The calendar analysis assumes that the goods arrived first and that the invoice was complete, and the county can change its schedule. [TX-010] [TX-011]

## An invitation

Analysts at the City of Houston or Harris County can run invoice-clock on an export of their own in about five minutes and tell us which field or definition is wrong. The code is free under the Apache 2.0 license, and the [field mapping](../../docs/texas-mapping.md) shows where each date comes from.
