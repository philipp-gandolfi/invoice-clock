# invoice-clock price

File: `carrier-offers.csv` · Offers: 5
> SYNTHETIC MODEL DATA. No real records.
> Fictional offers to a trucking carrier: quick pay, factoring and an early-payment discount.

| Offer | Description | Fee | Standard days | Paid after | Days earlier | Yearly cost, simple | Yearly cost, compounded |
|---|---|---:|---:|---:|---:|---:|---:|
| Q1 | Broker 1 quick pay | 3% | 35 | 2 | 33 | 34.2% | 40.1% |
| Q2 | Broker 2 quick pay | 2% | 35 | 2 | 33 | 22.6% | 25.0% |
| Q3 | Broker 3 quick pay | 5% | 45 | 5 | 40 | 48.0% | 59.7% |
| F1 | Factoring, flat fee | 2.5% | 35 | 1 | 34 | 27.5% | 31.2% |
| T1 | Early-payment discount 2/10 net 30 | 2% | 30 | 10 | 20 | 37.2% | 44.6% |

Reference rate for comparison: 4.05% a year.

Formulas: simple = fee / (1 - fee) × 365 / days earlier; compounded = (1 / (1 - fee)) ^ (365 / days earlier) - 1.
