# Dessert cup tray planner

A catering menu previews how many whole trays a kitchen could supply for
each proposed dessert. One tray holds six identical cups. Each cup uses
one base, one filling, one fruit layer and one finish. Each layer offers
eight recipes. The cards are independent alternatives, so previewing a
card consumes no stock.

The low twelve bits of a menu code contain four three-bit choices, from
base through finish in ascending bit order. The high four bits contain
the number of requested trays minus one. All 65,536 codes are valid.

## Counting portions

The 72 pantry balances cover prepared portions, main ingredients in
grams and companion ingredients in grams. Negative balances mean zero
available. Ingredients already used for prepared portions have been
deducted from raw stock. For each recipe, two gram requirements determine
how many additional portions can be made. Take the smaller of the two
whole yields and add the prepared portions.

For example, each oat base needs 25 g of oats and 4 g of butter. With
300 g of oats, 48 g of butter and two prepared portions, the base can
supply 14 cups. If the other layers suffice, a three-tray request scores
14 and displays two trays. Reducing the butter to 36 g leaves 11 cups
and displays one tray.

The score takes the minimum of the requested cup count and the four
yields. It skips raw stock when prepared portions already meet the
current limit, and stops at zero. The second stage rounds down to whole
trays. Companion ingredients can be shared among alternatives within a
layer. The four selected recipes draw on disjoint stocks.

## Reuse across different cards

The specialist builds a map from each field to the recipes that use it.
It applies all replacements before recalculating any affected recipe.
It tracks each yield in complete trays, capped at 16. This is exact
because rounding down and capping are nondecreasing, so applying them
to a minimum gives the minimum of the transformed operands. Prepared
and fresh portions must be added **before** rounding.

The first frame builds two tables. The lower six bits select one of
64 base and filling combinations. The upper ten bits select one of
1,024 fruit, finish and order-size combinations. Byte translation
applies a fixed upper limit to a row of yields at once. A table is
rebuilt only when one of its recipe capacities changes. Each reply
takes the smaller of two entries, in the original card order.

A general runtime could expose a pure component calculation keyed by
recipe choice, record its field dependencies and propagate only changes
in the tray count to the next stage. This shares work even when entire
requests rarely recur. Moving a transformation through a minimum requires
a monotonicity guarantee. Shared stock across selected layers would
require combining their demands. Larger choice sets can also make
eager table construction wasteful.

## Traffic and checks

Each of 24 frames shows 16 to 20 collections of 8 to 12 variants.
A collection fixes the base and order size. Ordinary browsing retains
six favourites and includes both unchanged stock and small adjustments.
The adverse case models switching between kitchen inventories with
36 to 60 balances replaced after each initial snapshot and larger
requests of 8 to 16 trays.

Run `python3 -B check.py`. The checks compare full ordered replies with
fresh scoring and a separate calculation using all four layers. They
also cover a hand-worked menu, stock limits and replayed prefixes. The
last two columns count affected recipes and changed whole-tray yields,
including all 32 initial calculations out of 768 possible per stream.

| Seed | Traffic | Cards | Distinct codes | Affected | Changed |
| --- | --- | --- | --- | --- | --- |
| 1 | Ordinary | 4,525 | 4,193 | 132 | 84 |
| 1 | Adverse | 4,384 | 4,095 | 728 | 628 |
| 2 | Ordinary | 4,466 | 4,146 | 126 | 72 |
| 2 | Adverse | 4,307 | 4,026 | 742 | 662 |

A kitchen switch can require nearly all capacities to be recalculated.
These counts omit table construction, dependency bookkeeping and each
card's final lookups.
