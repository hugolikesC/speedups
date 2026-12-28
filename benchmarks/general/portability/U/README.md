# Next-day offers for an online store

At closing time a shop chooses one advertised offer per product for the
next day. The policy protects stock during demand spikes and sets a minimum
markup on discounts. Prices are integer cents. All data are synthetic.

## Interface

`cases(seed)` returns `ordinary` then `adverse`. Each value is a pair of tuples
`(rows, ())`. Each row has nine nonnegative integer fields below 2³⁰ in this
order.

| Index | Meaning |
|---|---|
| 0, 1 | Positive day number and product number |
| 2, 3 | Positive list price and unit cost. List price covers cost plus at least 10%. |
| 4 | Units available at close |
| 5 | Units requested today, including unfilled demand |
| 6 | Positive usual daily demand in units |
| 7 | Proposed promotion percentage from 0 to 100. Zero means none. |
| 8 | Competing offer price. Zero means no quote. |

`compute(row)` returns the offer price, saving from list and reason code as
a tuple of three integers. Day and product identify the observation. The
policy uses only the other fields.

1. Empty inventory suppresses the offer and returns three zeros.
2. A proposed promotion takes priority over all other discounts (code 2).
3. Otherwise, if demand reaches triple its usual level and at most seven
   days of usual demand remain in stock, keep list price (code 3).
4. Otherwise start at list (code 1), or take 10% off for more than fourteen
   days of stock (code 4). Adopt a strictly cheaper competing offer (code 5).
5. Round discounted selling prices to the nearest cent, rounding halves up,
   before comparing offers. Raise any price below 110% of cost to that
   minimum rounded up to a cent (code 6).

For example, with a list price of 1005 cents, cost of 800, and usual demand
of 10, a 20% promotion gives 804 cents. The markup floor raises the offer
to 880 cents, so the result is `(880, 125, 6)` if stock is available.

## Streams and control

Each stream covers 24 products in day and product order over 21 days. Each
product has a weekly delivery of seven days of usual demand and one two-day
promotion. Ordinary demand varies around the usual volume and rises during
promotions. Closing stock cannot go below zero. Both streams share the first
fourteen days for a seed.

In the final week, featured products receive four to eight times their
usual demand. The ordinary stream features three products daily and the
adverse stream features twelve. Rival quotes normally refresh with daily
probability one quarter and refresh every day during the wider event.
Demand is generated independently of the resulting offers. The simulation
omits backorders and customer response to price changes.

`special(rows, requests)` unpacks each row and applies the policy in one
pass. It needs constant extra space apart from assembling the ordered
answers. Run `python3 -B check.py` in this directory with Python 3.10 or
later to compare both implementations with an independent pricing rule.
