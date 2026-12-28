# Ordering whole cartons from a warehouse count

A warehouse records stock using the same packaging as its product catalog.
Each row gives the warehouse, product code, packs per carton and units per
pack, followed by stock on hand, the reorder minimum and the target. When
stock falls strictly below the minimum, the buyer orders the fewest whole
cartons that bring it up to the target. Otherwise the order is zero.

For example, this row describes cartons of six packs of twelve units.

```text
WH03|SKU000000004120|06x12|0014:03:05|0014:04:00|0025:00:06
```

There are 14 cartons, 3 packs and 5 loose units on hand. That gives 1049
units, below the minimum of 1056. The gap to the target of 1806 is 757
units. Ten cartons supply only 720 units, so the result is **11**.

## Why the shortcut works

Each quantity has four decimal digits for cartons, two for remaining packs
and two for loose units, with leading zeros and fixed separators. A partial
carton contains fewer packs than a full one and a partial pack contains
fewer units than a full one. All three quantities in a row use the same
positive pack sizes. The target is at least the minimum.

`convert` computes totals in units and rounds up the shortfall.
`fast` compares the quantity strings directly. A larger carton count
outweighs any difference in the two smaller components. The same holds
for packs relative to loose units. Fixed widths therefore make text order
exactly match quantity order.

Below the minimum, start with the difference in whole carton counts.
The target's remaining packs and units can exceed the stock remainder
by less than one carton. Add one carton exactly when that target remainder
is larger. An equal or smaller remainder needs no adjustment. This removes
the need to parse the package sizes in the batch path.

## Batch assumptions and costs

The synthetic catalog has 256 products per seed. Dividing the row index by
256 gives a warehouse number and a product offset. Their combination is
unique across 8192 rows. Both paths accept different warehouse counts and
catalog settings for the same product in one batch.

A fresh dictionary groups identical complete rows. For distinct rows its
values already follow input order. With duplicates, `itemgetter` looks up
every original row in order, preserving repetitions. The dictionary costs
space proportional to the number of distinct rows. Building it and hashing
strings can outweigh savings on small or mostly distinct batches.

The shortcut requires normalized quantities. An export that spells one
carton as six leftover packs in this example can reverse a comparison.
Variable field widths or mixed packaging within a row also require a unit
conversion or normalization before comparison.
