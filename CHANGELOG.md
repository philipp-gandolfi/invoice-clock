# Changelog

## 0.2.0 (unreleased)

Los Angeles and Texas join Chicago. Contract 0.2 accepts every version 0.1 file.

- Texas: profile `texas` for Government Code chapter 2251, with `goods_received_date`, `service_completed_date`, `dispute_notice_date` and `interest_paid`, a single-record schema and the rules IC-020 to IC-028; IC-029 stays free.
- Texas: `price --interest FILE` prices every late invoice at the rate of the state fiscal year in which it became overdue, with the rate and its source, and compares it with recorded interest; `--overdue-day 46`, `--rates FILE` and `--as-of` cover the longer period, a new fiscal year and open invoices. `measure` adds the statutory stretch for paid and open invoices.
- `calendar`: the wait a published payment calendar sets by itself, for each gap between two runs, in Markdown and CSV.
- Houston case study "The 31st day" with its claims ledger, a field mapping, a SYNTHETIC model county with its reports and a public extract of Harris County's 2027 payment schedule.
- Los Angeles: profile `pass_through` with its own submission event, a single-record schema and the rules IC-009 to IC-015; IC-016 to IC-019 stay free.
- Los Angeles: named stretches for provider submission, linked funding, provider advances and settlement.
- `aging`: contract aging at the close of a chosen day, in Markdown and CSV, with explicit exclusions and review flags.
- Los Angeles case study with claims ledger, source register and data assessment; a public extract of five historical cash requests; a SYNTHETIC demonstration with its reports; a monthly report template and a field mapping.
- Every command refuses, before writing, an output that names an input or another output, directly, through a symlink or through a hard link (exit status 2).
- Repository: release workflow with SBOM, signed build provenance and an approval step; OpenSSF Scorecard; dependency review; weekly link check; every action pinned to a commit SHA and kept current by Dependabot; owner review through CODEOWNERS; pull request template; issue form for corrections to a fact, date or source.

## 0.1.0 (2026-12-04)

First public version.

- Data contract 0.1: thirteen fields, the date chain, the profiles `payer` and `vendor`, eight rules (`contract/`).
- `check`: rules IC-001 to IC-008, line by line, as text, Markdown and JSON; exit status 1 on errors. The CSV is read strictly, so a quotation mark that is never closed stops the run instead of swallowing rows; every row of a repeated record ID is reported.
- `measure`: seven stretches for a payer's export and two for a vendor's list, in calendar or business days, overall or per unit, each number labeled with the rows it measured, the rows without the dates it needs and the rows left out for an error or an anchor date outside the reporting window.
- `price`: yearly cost of early-payment fees and terms such as 2/10 net 30, and the cost of waiting at a given rate. Impossible offers and results outside the numeric range are refused with the same messages as the calculator.
- Calculator for the browser (`docs/`), tested against the same reference values as the Python package.
- Synthetic model files and the reports they produce (`examples/`).
- Case study "What waiting costs Chicago" with its claims ledger, checked on pushes to main and on pull requests.
