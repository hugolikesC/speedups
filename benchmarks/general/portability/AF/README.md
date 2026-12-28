# Price lookup by product and production speed

An online print shop quotes a buyer who qualifies for several price groups.
The store supplies the applicable offers in priority order. A request asks
for one exact product and service tier. The first matching row sets the
price, even if a later offer costs less. Discounts do not stack. A missing
tier stays unavailable.

Each row is a tuple of product number, tier, price group and price in cents.
Product numbers range from 1 to 99,999,999. Tiers 0 through 4 mean economy,
standard, priority, next day and same day. Group 0 is a campaign, group 1
a trade agreement and group 2 the retail list. Prices are positive integers.
All row fields fit signed 31-bit integers.

The lookup key is ten times the product number plus the tier. For example,
a request for 421 asks for product 42 with standard production. If its
trade price is at index 17 and its retail price at index 480, the result
is 17. Results are zero-based indices in request order, including repeated
requests. An absent key returns -1. Eligibility and priority are settled
before lookup. No comparison across different speeds is implied.

## Generated traffic

Both jobs share one seeded catalog of 128 products. All offer economy and
standard service. The fastest available tier is standard for 32 products,
priority for 48, next day for 40 and same day for 8. Service prices are
100%, 120%, 160%, 240% and 360% of the base price, rounded to cents.
A campaign covers 52 products at the first two speeds with 20% off.
Trade rates cover 80 products at up to the first three speeds with 10% off.
Both discounts apply separately to rounded retail prices. The two product
groups overlap and both precede retail.

The ordinary page compares all five speeds for 12 products. The adverse
page checks same-day availability across 60 products. At most eight can
match and those offers appear only in retail. Product numbers, group
membership, prices, supported speeds and browsing order vary with the seed.

## Baseline and checks

`special` builds a fresh dictionary of first indices with `setdefault`
and looks up every requested key. For n rows, q requests and d distinct
keys, expected work is O(n + q) and temporary index space is O(d), plus
the q results. Setup reads every offer even for a small page. The index
does not survive the call.

Run `python3 -B check.py` from this directory with Python 3.10 or later.
The reference decodes each key and scans raw fields in order. Checks cover
both seeds, missing speeds, overlapping offers, the first and last rows,
repeated requests and changed priority matches.
