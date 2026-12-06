# Map a pass-through export

Use one provider invoice per row. Keep a separate export with one cash request per row when reporting what the City owes LAHSA. A row's `amount` always belongs to that row's invoice. The [contract](../contract/invoice-clock.contract.yaml) and [single-record schema](../contract/pass-through.schema.json) describe the fields.

| Source event | Contract field | Meaning |
|---|---|---|
| Last day of the billed service period | `service_period_end` | The end of work covered by this invoice |
| Printed invoice issue date | `invoice_date` | The vendor's invoice date |
| First documented receipt of a submission | `submitted_date` | Receipt by the immediate payer, including incomplete submissions |
| Receipt confirmed complete and accurate | `received_date` | The existing version 0.1 definition |
| Applicable submission deadline | `submission_due_date` | Copy the actual contract deadline |
| Contract or work order | `contract_id` | Stable identifier within the paying organization |
| Funding organization | `funder_id` | Public organization or pseudonymous ID |
| Documented funding arrangement | `funding_basis` | `reimbursement`, `advance`, or blank for unknown |
| Linked request issue date | `funder_invoice_date` | Request date from the intermediary to the funder |
| Linked funder remittance received | `funder_paid_date` | Full funding receipt for the allocated invoice |
| Provider advance deadline | `advance_due_date` | Scheduled disbursement date from the applicable agreement |
| Allocated advance disbursed to provider | `advance_date` | An actual provider advance, which may precede service or invoicing |
| Final settlement of the provider invoice | `paid_date` | Full settlement date, matching version 0.1 |

For the City monthly invoice report, map LAHSA's cash request as the invoice, City LAHD as `payer_unit`, LAHSA as `payee_id`, and City contract as `contract_id`. Enter the City's first recorded receipt as `submitted_date`, its completeness confirmation as `received_date`, and final City settlement as `paid_date`. The default aging command then measures days pending since first receipt. A mailing or issue date alone leaves `submitted_date` empty.

## Linked reimbursement stretches

| Stretch | Start → end | Coverage |
|---|---|---|
| `provider_submission` | `service_period_end` → `submitted_date` | Rows with both dates |
| `intermediary_review` | `submitted_date` → `funder_invoice_date` | Explicit reimbursement rows with both dates |
| `funder_wait` | `funder_invoice_date` → `funder_paid_date` | Rows with both dates |
| `intermediary_payment` | `funder_paid_date` → `paid_date` | Explicit reimbursement rows with both dates and provider settlement |
| `vendor_wait` | `invoice_date` → `paid_date` | Finally settled invoices |
| `open_age` | `invoice_date` → `export_date` | Open invoices with an export date |
| `submission_lateness` | `submission_due_date` → `submitted_date` | Signed interval against the stated deadline |
| `advance_lateness` | `advance_due_date` → `advance_date` | Signed interval against the stated deadline |

`measure` accepts calendar days or weekdays with supplied holidays. Its counts describe each applicable population. For signed lateness stretches, an early event has a negative value. Unknown endpoints count under “no date.” An error or an anchor outside the measurement window goes under “left out.”

Provider advances and final invoice settlement are separate events. An advance supplies liquidity before final settlement. Reimbursement-specific stretches require `funding_basis=reimbursement` and a documented allocation between that invoice and the request. Several provider invoices may share a cash request. Their amounts are provider invoice allocations. Use the distinct cash-request ledger for request face values and City aging.

`aging --start-field funder_invoice_date` is available for a ledger whose rows already identify distinct cash requests. The settlement endpoint is then `funder_paid_date`. Explicitly choose `invoice_date` when the question is elapsed time since issue. Every report prints the selected start and endpoint.

For direct HSH contracts, use `payer` for paid exports, `vendor` for a provider's own paid/open list, or `pass_through` for contract aging. Add funder dates only when the record documents a further funding leg. The public HSH portal demonstration shows invoice, contract, amount, date, status, and CSV download controls. Its exact downloadable column definitions require confirmation against an authorized export. [LA-014]

The tool expects fully unpaid or finally settled invoices. For partial payments, retain transaction and allocation records and reconcile remaining balances before treating face-value totals as payable balances. Corrections, reversals and reopened invoices need their own dated event history for historical reporting. A snapshot covers the input ledger supplied, including its completeness limits.
