# Storefront prices for a rotating catalog

A shop sells a small selection of its warehouse catalog online. Each
incoming snapshot refreshes one product card. The row already contains
the current inventory, listing decision and eligible offers. Snapshots
can repeat a product ID and must be processed in arrival order.

## Input and output

Each row has nine plain integer fields in the following order. All
fields are nonnegative and at most 2**30 minus one.

| Index | Field | Meaning |
|---|---|---|
| 0 | SKU | Product identifier used to associate a card with its row |
| 1 | Listed | 1 for published, 0 for hidden |
| 2 | Stock | Individual units on hand |
| 3 | Reserved | Units already committed, at most stock |
| 4 | Pack size | Positive number of units sold together |
| 5 | Regular price | Positive price per pack in cents |
| 6 | Fixed offer | Pack price up to the regular price, or 0 for none |
| 7 | Discount | Percentage offer in basis points from 0 through 10000 |
| 8 | Price floor | Minimum permitted pack price from 1 through regular price |

The answer is a tuple of status, displayed cents and crossed-out cents.
A hidden listing returns (0, 0, 0). A listed item with less than one
unreserved pack returns status 1, the regular price and zero. Otherwise
the status is 2. Apply the cheaper of the fixed and percentage offers
without stacking them. The discount amount is calculated on the regular
price, rounding half cents up. Enforce the floor and cross out the
regular price only if the final price is lower.

For example, (3, 1, 12, 6, 6, 101, 0, 5000, 1) has one pack available.
The discount rounds from 50.5 to 51 cents, giving (2, 50, 101).

## Traffic and checks

Each case contains 512 rows and an empty request tuple. The ordinary
stream refreshes all 256 SKUs, with 16 listed and 240 idle, then sends
256 more snapshots for the listed products as reservations, shipments,
stock receipts and promotions change. The adverse stream models a
clearance event that lists 224 SKUs. Two catalog passes revise prices
and percentage offers across a much wider range of products.

`compute` reads one row by integer index. The `special` baseline computes
all cards directly in a single loop. It rounds the amount payable down
on half-cent ties, equivalent to rounding the discount up. The job
requires no price history, cache or separate preprocessing. It excludes
tax, shipping, cart-level offers and updates to the warehouse ledger.

Run `python3 -B check.py` in this directory with Python 3.10 or later.
The check uses a separate quotient-and-remainder calculation, verifies
exact types and order, and exercises both seeds and boundary cases.
