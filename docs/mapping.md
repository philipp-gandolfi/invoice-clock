# Mapping the contract to other date sets

The contract names one date for each step an invoice takes. This page shows how those dates line up with the four dates that Chicago's financial system records, according to the City's Office of Inspector General, and with the five dates a payee can use to follow a payment.

| invoice-clock field | Chicago FMPS field, as described in the OIG audit | A payee's five dates | Meaning |
|---|---|---|---|
| `service_date` | not recorded as such | earned | The work was delivered or the goods arrived. |
| `invoice_date` | Invoice Date | reported | The date on the vendor's invoice. |
| `received_date` | Invoice Received Date | | The paying unit confirmed the invoice complete and accurate. |
| `approved_date` | not listed among the four dates | | The paying unit approved the invoice for payment. Optional in the contract. |
| `finance_received_date` | Comptroller Received Date | | The central finance office received the complete invoice. |
| `due_date` | not listed among the four dates | due | The payment date the contract terms allow. |
| `paid_date` | Payment Date | | The payer made the payment. The money can reach the payee later. |
| (not in the contract) | | available | The money reached the payee's account. |
| (not in the contract) | | allocated | The payee put the money to work. |

Source for the FMPS fields: City of Chicago Office of Inspector General, *Audit of the Department of Finance's Payment Timeliness*, August 11, 2026, https://igchicago.org/wp-content/uploads/2026/08/Audit-of-DOFs-Payment-Timeliness.pdf

## What follows from the mapping

- Map the four FMPS dates to `invoice_date`, `received_date`, `finance_received_date` and `paid_date`, and supply the invoice ID, paying unit, pseudonymous payee ID, amount and currency, which the `payer` profile also requires.
- Use one row per invoice. For an invoice paid in parts, use the date of the final payment. A file with one row per payment would count an invoice more than once, and `check` reports the repeated ID (`IC-007`).
- Without `approved_date`, the stretches `review` and `handoff` report every row under "no date"; `department` still covers the whole time between receipt and the finance office.
- `due_date` is optional. With it, `check` reports invoices paid after their due date as notices (`IC-008`).
- `currency` takes an ISO 4217 code such as `USD`. The validator checks the three-letter format, not the list of codes.
- The payee's last two dates, when the money becomes available and when it is put to work, are not part of the contract. If you track them, document when funds became available and keep the allocation date in a separate column for your own records; `check` and `measure` ignore columns outside the contract and measure only the dates the contract defines.
