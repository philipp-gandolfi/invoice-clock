# Mapping the contract to other date sets

The contract names one date for each step an invoice takes. This page shows how those dates line up with the four dates that Chicago's financial system records, according to the City's Office of Inspector General, and with the five dates a payee can use to follow a payment.

| invoice-clock field | Chicago FMPS field, as described in the OIG audit | A payee's five dates | Meaning |
|---|---|---|---|
| `service_date` | not recorded as such | earned | The work was delivered or the goods arrived. |
| `invoice_date` | Invoice Date | reported | The date on the vendor's invoice. |
| `received_date` | Invoice Received Date | | The paying unit confirmed the invoice complete and accurate. Chicago's 30-day goal starts here. |
| `approved_date` | not listed among the four dates | | The paying unit approved the invoice for payment. Optional in the contract. |
| `finance_received_date` | Comptroller Received Date | | The central finance office received the complete invoice. |
| `due_date` | not listed among the four dates | due | The payment date the contract terms allow. |
| `paid_date` | Payment Date | available | The payment was made. |
| (outside a payer's export) | | allocated | The payee put the money to work. |

Source for the FMPS fields: City of Chicago Office of Inspector General, *Audit of the Department of Finance's Payment Timeliness*, August 11, 2026, https://igchicago.org/wp-content/uploads/2026/08/Audit-of-DOFs-Payment-Timeliness.pdf

## What follows from the mapping

- The four FMPS dates match the four dates the `payer` profile requires: `invoice_date`, `received_date`, `finance_received_date` and `paid_date`. An export with those four dates can be read with the `payer` profile once its columns carry the contract's names.
- Without `approved_date`, the stretches `review` and `handoff` stay empty and `measure` says so; `department` still covers the whole time between receipt and the finance office.
- `due_date` is optional. With it, `check` reports invoices paid after their due date as notices (`IC-008`).
- The last of the payee's five dates, when the money is put to work, never appears in a payer's export. A payee who wants to measure it keeps that date in their own list (the `vendor` profile).
