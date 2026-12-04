# What waiting costs Chicago

*A case study for invoice-clock, December 2026. Independent open-source project. Not affiliated with or endorsed by the City of Chicago, its Office of Inspector General, or Cook County. Every bracketed ID points to a row in the [claims ledger](claims-ledger.md) with its source. A check on pushes to main and on pull requests confirms that each cited ID has a sourced row and that the citing paragraph avoids the wording the row prohibits. A reviewer verifies each claim against its source.*

Chicago has set itself a goal: pay contractors within 30 days of receiving a complete and accurate invoice [CHI-002]. In August 2026, the City's own watchdog set out to test that goal and found that the records could not show whether it was met [CHI-001].

The goal comes from a mayoral executive order of May 2023, while standard City contracts allow payment within 60 calendar days [CHI-002]. After applying the Department of Finance's own filters to payments from January through June 2024, the auditors reviewed about 82,000 rows. Roughly 400 had at least one date out of order, 35 a date outside the report period and 10 had missing dates [CHI-004]. The City's financial system takes blank, out-of-order and future dates without complaint, and some departments type the receipt date into the invoice date field [CHI-003]. No single system follows an invoice from receipt to payment; departments run their own invoicing systems [CHI-005].

## Three estimates, likely three clocks

At hearings on the 2024, 2025 and 2026 budgets, the Department of Finance gave three estimates of its speed: 120 days, seven business days, and two days, down from five. The auditors said the first likely included the time an invoice spends in other departments, and the later two likely covered only Finance's own processing time [CHI-006].

If the auditors are right, the figures need not contradict each other: they time different stretches of the same clock. That is the gap invoice-clock is built for. Every number it reports names the two dates it spans, the kind of days it counts and the rows it left out.

## Who waits

The audit points to firms owned by minorities, women or disadvantaged owners, which tend to be smaller and to have less access to capital. For them a late check can mean a late loan installment or payroll, and a reason not to bid on City work again [CHI-009]. An Illinois law makes local governments pay interest on late bills, but Chicago exempted itself from it in 1987 under its home-rule powers [CHI-008].

## Not only City Hall

Money waits in the other direction, too. The second installment of Cook County's tax-year 2024 property tax bills went out four months late, and WTTW reported that the delay cost Chicago Public Schools an additional $33 million in borrowing costs [CHI-010]. In 2026 the next bills slipped again, by about two months. On June 9, the County announced it would reopen a no-interest bridge loan fund of up to $300 million for eligible taxing districts wholly within suburban Cook County; applications opened on July 20 [CHI-011].

Chicago is also a freight town. About one in four U.S. rail carloads and intermodal units starts, ends or passes through the Chicago area [CHI-013]. FreightWaves describes standard broker payment terms of 30 to 45 days, and quick pay that often arrives within 24 to 72 hours for a fee most commonly between 1.5% and 5% of the load value [CHI-012]. A 3% fee for being paid 33 days earlier works out to about 34% a year, or about 40% compounded [CHI-014].

## What invoice-clock does

For the City's next financial system, the audit recommends a data dictionary and controls that stop missing, out-of-order and out-of-range dates. At the time of the audit, the City had recently selected a contractor for that system and had no target date for its launch [CHI-007]. invoice-clock is one open way to write such controls down and test them:

- `check` reads an export against an open data contract and reports every missing, reversed or impossible date, line by line.
- `measure` reports each stretch of the clock on its own, with its label, and says how many rows it measured and how many it set aside.
- `price` turns waiting time and early-payment fees into yearly rates.

The export in this repository is synthetic. In it, the finance step takes a median of 2 business days, while one invoice in ten waits 83 calendar days or more from its invoice date [CHI-016]. Both numbers hold for the same file because they time different stretches.

## Honest limits

The City's public Payments dataset lists a voucher number, amount, check date, department, contract number and vendor name, but no invoice, receipt, approval or due date [CHI-015]. A citywide measurement therefore needs internal data.

invoice-clock has run only on synthetic data and has not been tested against a City export. A payer export lists paid invoices, so its 30-day shares describe paid invoices; open invoices need their own count of age. The interest figures are illustrations, not legal or financial advice.

## An invitation

Departments, vendors and the team building the City's next system are welcome to use the contract, open an issue or ask for changes. The tool is free under the Apache 2.0 license.

Philipp Gandolfi, Gandolfi Insight · philipp.gandolfi@gmail.com · [GitHub](https://github.com/philipp-gandolfi/invoice-clock)
