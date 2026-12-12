# Grocery receipts and stock review

`cases(seed)` in `cases.py` returns two `(name, evaluate, batches)` triples. Each batch is a list of product codes. Repeated codes arrive as separate strings with equal values. All products, prices, stock levels and requests are synthetic. Each application uses its own seeded generator and a fixed, read-only catalogue. The evaluator computes each answer on demand.

## Receipt lines

In `g-receipts`, one basket is one batch and each scan needs an HTML table row. The catalogue has 12 foods, four brands and three pack sizes. One variant per food is a staple. A basket contains four to eight staples and three to ten other products in shuffled order. Each pick has a one-in-five chance of a second unit scanned immediately afterwards.

The renderer looks up the offer, escapes the product name and formats the pack price and cost per 100 g. It rounds the discounted price to cents before computing the unit price. Both steps round half cents up.

## Stock review

In `g-restock`, the buyer reviews 900 product codes once in shuffled pages of 30, then spot-checks 45 distinct codes sampled from that review. Most requests have no earlier occurrence. For each matched code, the evaluator decodes an in-memory JSON document and adds quantities across bins and incoming deliveries, then subtracts allocated units.

At or above the minimum the answer is integer zero. Below the minimum it is the smallest number of whole cases needed to reach the target. The 18 unmatched codes return `None`.

## Reproduce

Run from this directory with CPython 3.10 or later. Only the standard library is needed.

```sh
python3 -B check.py
```

The checker verifies prices with decimal arithmetic, generates expected markup independently and adds whole cases until stock reaches its target. It checks result types, duplicates, boundary values, replay in reverse order and isolation from the global random generator.

| Application | Seed | Batches | Requests | Distinct codes | Within-batch repeats |
| --- | ---: | ---: | ---: | ---: | ---: |
| Receipts | 131047 | 60 | 916 | 135 | 167 |
| Receipts | 700823 | 60 | 918 | 142 | 172 |
| Stock review | Both | 32 | 945 | 900 | 0 |

The workloads exclude network delays, catalogue updates and shopper-specific offers. A change in pricing or inventory would require a new snapshot. Counts of stored answers alone do not measure memory use since HTML rows and integers differ in size.
