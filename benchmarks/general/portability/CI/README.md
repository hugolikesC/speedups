# Reconcile online store quotes from mixed devices

Storefront clients queue cart lines while offline. On ingestion the store reconstructs each line from the displayed unit price and the settings recorded at checkout. Each line stands alone. The receiver preserves arrival order, including duplicates, even if a device changes its settings.

## Input and arithmetic

Each row has ten integer fields in this order. All amounts are cents in one currency. A basis point is one hundredth of a percent.

| Index | Field | Valid values |
|---|---|---|
| 0, 1, 2 | Device, local sequence, product | Each from 0 through 2³⁰ − 1, for tracing only |
| 3 | Quantity | 1 to 500 |
| 4 | Displayed unit price | 0 to 1,000,000 |
| 5, 6 | Offer and argument | See below |
| 7 | Percentage rounding scope | 0 per line, 1 per unit |
| 8 | Tax rate | 0 to 10,000 basis points |
| 9 | Price includes tax | 0 for tax added at checkout, 1 for included |

Multiply quantity by unit price to obtain the listed subtotal. Apply one offer.

- 0 uses no discount and argument 0.
- 1 discounts 0 to 10,000 basis points. Round the discount on the subtotal or round on one unit and multiply by quantity, according to the device setting.
- 2 deducts a line voucher of 0 to 500,000,000 cents, capped at the subtotal.
- 3 makes every kth unit free, with k from 2 to 500.

Round to the nearest cent with ties upward. Compute tax once on the discounted amount. Multiply by the rate in basis points and divide by 10,000 for added tax or by 10,000 plus the rate for included tax. Round the tax itself, then add it to the discounted amount or extract it from that amount.

The result is a tuple of the listed subtotal, discount, net amount excluding tax, tax and total due. For example, `(7, 11, 204, 3, 195, 1, 1000, 1, 500, 1)` gives `(585, 60, 500, 25, 525)`. Each unit earns a 20-cent discount after rounding.

## Batches and checks

`cases(seed)` returns two jobs of 384 lines each. Each job is a pair of an immutable row tuple and empty requests. Sixteen device profiles combine both rounding scopes, both tax treatments and four rates. Each supplies 24 lines.

Ordinary uploads arrive one device at a time from a 64-product catalog. A line has a one-in-ten chance of using a voucher instead of the catalog offer. The adverse sale backlog interleaves devices by sequence, draws from 512 products and uses vouchers on one in three draws on average.

`compute(row)` reads individual fields. The comparison implementation `special(rows, requests)` unpacks each row and performs the arithmetic in one pass. For n lines it uses O(n) work and O(n) space to assemble the result, with constant arithmetic work per line. The model excludes shipping, currency conversion, stacked promotions and order-wide tax reconciliation. These are synthetic checkout rules.

Run `python3 -B check.py` with Python 3.10 or later. The checks use an independent rational arithmetic reference, both seeds, reversed arrival order and boundary examples.
