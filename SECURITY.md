# Security and data

invoice-clock reads local files and never connects to a network. The calculator runs in the browser and sends nothing anywhere.

- **Never post real data.** Issues, pull requests and discussions are public. Do not share real vendor names, invoice contents, bank or account details, or personal data. Use synthetic or anonymized rows.
- **Report a problem privately** in the Security tab of this repository (*Report a vulnerability*) or by email to philipp.gandolfi@gmail.com. You will get an answer within a week.
- **Check a release before you use it.** From version 0.2.0 on, every release file carries signed build provenance. Verify a download with `gh attestation verify <file> --repo philipp-gandolfi/invoice-clock`.
