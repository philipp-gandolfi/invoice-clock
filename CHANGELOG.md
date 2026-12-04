# Changelog

## 0.1.0

First public version.

- Data contract 0.1: thirteen fields, the date chain, the profiles `payer` and `vendor`, eight rules (`contract/`).
- `check`: rules IC-001 to IC-008, line by line, as text, Markdown and JSON; exit status 1 on errors.
- `measure`: seven stretches for a payer's export and two for a vendor's list, in calendar or business days, overall or per unit, each number labeled.
- `price`: yearly cost of early-payment fees and terms such as 2/10 net 30, and the cost of waiting at a given rate.
- Calculator for the browser (`docs/`), tested against the same reference values as the Python package.
- Synthetic model files and the reports they produce (`examples/`).
- Case study "What waiting costs Chicago" with its claims ledger, checked on every push.
