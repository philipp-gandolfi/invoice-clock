# Public data assessment

Checked Dec. 6, 2026. The [source register](sources.csv) records publishers, dates and locators. The five-row [historical evidence extract](../../examples/public/city-cash-request-observations-2026-12-06.csv) preserves the documented submissions. [LA-010]

| Source | Format and time coverage observed | Fields or events | Measurement coverage |
|---|---|---|---|
| CAO invoicing guide | Three-page PDF, linked from the former public portal | Program, contract and cash-request documentation requirements, provider billing deadline, review and payment stages | Process definitions, with request-specific dates requiring the underlying record |
| Court order about public websites, June 2024 | Court-filed PDF | Confirms a City website with paid invoices for Roadmap, Alliance and Inside Safe existed by the June 6 hearing | Earliest dated verification found in this review. Initial posting date and complete series start remain open |
| Court-filed A&M report, May 14, 2025 | PDF, Figure 3.23 and printed pages 92–96 | Request number, City contract, amount requested, months covered, submission dates from Oct. 26, 2023, through Oct. 29, 2024, and a documented partial payment | Five source rows transcribed. Zero verified full settlement date pairs. One source-documented partial-payment pair |
| CAO legacy `/Homeless/` route | HTML retrieved Dec. 6, 2026 | Notice of moved content and timed redirect to the new homepage | The old invoice directory was unavailable at that route during this review |
| CAO `/content/homeless/index.cfm` | HTML retrieved Dec. 6, 2026 | Strategy and oversight meeting materials | A complete invoice register with linked settlement dates was unavailable on the inspected page |
| April committee presentation | PDF dated April 10, 2026, City balances as of April 8 and provider balances as of April 9 | Program/contract summaries, outstanding amounts, reported days, explanations | Published summary observations lack the full pair of dated events for each invoice |
| HSH June provider-portal presentation | Official County PDF, printed slides 9–16 | Invoice number, contract, amount, invoice date, status, attached files, notes, CSV download control | Demonstration screens contain test values. Production CSV column definitions and event meanings require an authorized export |

The first two sources describe the historical portal. The current page inspection establishes accessibility and coverage on the check date. It cannot establish the complete historical archive or that other public records contain no payment dates. A complete provider-to-request allocation and full settlement evidence remain necessary for a population-wide City-to-LAHSA measurement. [LA-006] [LA-010] [LA-014]

## Transcription checks

The evidence CSV's physical lines 5–9 correspond to A&M Figure 3.23 rows Old Roadmap 22, Old Roadmap 23, New Roadmap 1, New Roadmap 2 and New Roadmap 5. All five request IDs, contract IDs, submission dates and requested amounts were checked against the table. The New Roadmap 2 partial-payment date and amount were checked against printed page 96. Its Aug. 2–9, 2024 interval is seven calendar days. The other four rows lack an independently verified payment date pair in the extract. Full settlement fields remain empty. [LA-010]

Reported durations of 26, 21, 13 and 32 days in the source remain source observations. The extract leaves exact payment dates empty where the report gives a duration alone. The New Roadmap 5 payment was described as partial and unconfirmed in accounting data. Treat the five request amounts individually because the document discusses advances and overlapping accounting periods. [LA-010]

## Initial assignment facts reviewed

| Assignment item | Review outcome |
|---|---|
| B26003, May 21, 2026 | Report identity, invoice-submission population and recommendation verified in original County report |
| 83% late submissions | Verified for County-funded invoice receipt dates July 1, 2025–Feb. 28, 2026. The report opening uses latest available records as its broader scope |
| $75.6 million and $51.2 million / 68% | Verified as LAHSA-reported accounts payable across funding sources on March 4, with the latter more than 30 days past due |
| Monthly provider advances averaging over 25 days late | Verified for July 1, 2025–Feb. 28, 2026 against the applicable advance schedule |
| Approximately $47.2 million | Verified as duplicate receivable entries overstating the reported cash balance at the review, requiring accounting correction |
| Direct HSH contracting in 2026–27 | Updated from a planned transition to the official July 1 announcement of completed direct administration |
| Unverified February media figures | The original committee packet was reviewed, but the media-reported amounts were not verified. They are omitted from all public project material. |
| City monthly reporting amendment | Adopted committee report verified against the April 29 Council action, recorded May 1. Recommendation 4 retains the monthly and quarterly reporting language |
| Developments after April | Sept. 23 advance model report read, including scanned pages 1–5. Official Council file records October adoption of the committee's note-and-file recommendation |
| State 45-day prompt-payment context | Left outside this local-government report. The project makes no local statutory deadline claim |

The audit figures above are historical observations from B26003. Their source populations and accounting meanings differ. The repository's computed results use fictional invoice rows. [LA-001] [LA-002] [LA-003] [LA-004] [LA-012]

## Input still needed for an operational run

An authorized export should contain stable request and contract identifiers, the invoice issue date, first receipt, completeness confirmation, final settlement or open status, currency, and remaining balances or a separate payment-allocation ledger. Linked provider analysis also needs provider submission and service-period dates, funding-request identifiers, allocations, funding basis, and advance schedules. Map these to the [contract](../../contract/invoice-clock.contract.yaml), review any ambiguous source event with its owner, and preserve the original dated export. [LA-011] [LA-013]
