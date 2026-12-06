# Who waits in Los Angeles

Independent open-source project. Not affiliated with or endorsed by the City of Los Angeles, the County of Los Angeles, the Los Angeles Homeless Services Authority or any of their departments.

*A case study for invoice-clock, checked Dec. 6, 2026. Each bracketed ID leads to the [claims ledger](claims-ledger.md).*

Los Angeles has asked for a clearer account of the time between a homelessness services invoice and its payment. In April, the City Council adopted instructions for monthly public reports showing the status of LAHSA invoices by contract, how many days each has been pending and an explanation when the wait exceeds 30 days. That gives staff a concrete question to answer at each reporting date. [LA-007]

The County's May review points to another part of the same process. Examining invoice receipt dates from July 1, 2025, through Feb. 28, 2026, the Auditor-Controller reported that 83% of invoices from County-funded providers were submitted late. The review recommended continued monitoring of submission timeliness and work with providers to understand the reasons. The percentage describes submissions against their deadlines. [LA-001]

## Several dates behind one payment

The City's published invoicing guide describes a reimbursement process in which a provider performs work and submits an invoice to LAHSA. LAHSA then requests cash from the City and passes funds to providers. The guide describes different documentation requirements for Alliance, Roadmap and Inside Safe. A contract identifier helps keep those pathways visible. [LA-006]

Each event gives the next report a possible starting point. The end of the service period answers when the billed work ended. Initial submission records when the payer first received the invoice. Confirmation that the invoice is complete marks a later event when additional documents were needed. A request to the funding government and the receipt of its payment describe another interval. [LA-013]

The distinction matters for the monthly City report. Staff can map each LAHSA cash request as an invoice, record the City's initial receipt and group the open requests by City contract. The resulting age runs from that receipt to a stated close-of-day cutoff. A payment made after the cutoff remains open in the historical snapshot. [LA-011]

## What the public records establish

The May County review also recorded LAHSA's reported accounts payable across several funding sources as of March 4, 2026. Of approximately $75.6 million, about $51.2 million, or 68%, was more than 30 days past the due date. Those balances describe that dated review and its population. An invoice's age since submission measures a different interval from days past its contractual due date. [LA-002] [LA-013]

The public sources support a careful reading of individual records. A court-filed review reproduces five Roadmap cash requests with amounts requested and submission dates. For one, submitted Aug. 2, 2024, it documents a $32.7 million payment on Aug. 9, seven calendar days later, against a larger request. The [historical extract](../../examples/public/city-cash-request-observations-2026-12-06.csv) preserves those labels and leaves full settlement dates empty. That partial-payment observation covers one request. [LA-010]

The five requests provide zero verified full-settlement date pairs in this extract. The source also describes difficulties linking City accounting entries to individual cash requests. The current CAO homepage routes visitors to a revised site, while the accessible strategy page supplies meeting materials. A complete, matched invoice-to-final-payment export remains an open input for this project. [LA-010]

## Advances need their own record

The funding process has continued to change. HSH announced that it assumed direct administration of County-funded homelessness programs effective July 1, 2026, including hundreds of provider work orders. Its public provider portal demonstration shows invoice status and a CSV download control. These existing systems offer a place to map and review the date definitions. [LA-008] [LA-014]

On the City side, a September legislative analyst report describes an administrative advance model with quarterly advances, reconciliation and monthly cash activity reporting. The Council received and filed that report in October. An advance can arrive before the invoice it eventually supports, so the extension records provider advances separately from final settlement. Reimbursement-specific measurements require an explicit funding basis and a documented link. [LA-009] [LA-011]

## A report staff can reproduce

The new `pass_through` profile adds those fields to invoice-clock. It checks the dates and measures the named intervals. The `aging` command produces invoice details and contract summaries in Markdown and CSV, with a blank explanation column. Each output states its cutoff, endpoints, calendar-day basis and omitted-row counts. Currency totals remain separate. [LA-011]

The supplied demonstration is SYNTHETIC. Ten of its 12 submissions occur after their stated deadline. Its purpose is to exercise the controls and report layout with fictional records. Public records and the synthetic demonstration have separate source labels. Partial payments require transaction-level reconciliation before invoice face values can represent remaining balances. [LA-012] [LA-011]

The invitation is small. Try the free Apache 2.0 contract on an authorized export and identify a field definition or result that needs correction. The [monthly report template](../../docs/aging-report-template.md) gives staff a starting point, and the ledger keeps the public statements tied to their evidence. [LA-011]
