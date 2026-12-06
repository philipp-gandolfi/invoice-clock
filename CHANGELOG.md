# Changelog

## Unreleased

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
