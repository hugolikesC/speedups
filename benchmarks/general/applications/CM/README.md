# Shelf replenishment across a trading day

A retail dashboard shows 32 products for the next shelf check. Each
product's score is its display target minus the units on its shelf.
A positive score indicates a shortage. A negative score indicates surplus.
The list always contains the requested number of products, even if some
need no replenishment. Larger shortages come first, with smaller product
IDs breaking ties.

## Session

Each seed generates eight departments of 400 to 499 products each. Shelf
targets start at one to three packs. Pack sizes range from 4 to 16 units.
The 43 updates span an opening stock count, a quiet period, a morning
rush, a temporary display, a second rush and a closing count. Empty
updates request the current list.

A checkout period concentrates about half its scanned lines in a busy
department. Repeat purchases of a product become one replacement score
for the period. Refills add one pack to each underfilled shelf in the
selected department. The display adds one pack to each affected target
until removal. Counts include unchanged readings and corrections of up
to two units. Only the starting scores, list size and successive batches
of replacement scores reach the ranking algorithm.

## Online implementation

`special(initial, k)` groups product IDs by their current score. Each
`apply(batch)` moves changed IDs between sets and deletes empty groups.
A refresh sorts occupied scores high to low, then sorts IDs in each
visited group low to high until it has enough entries. The reply is an
immutable tuple.

The last selected score is the cutoff. If every changed score stays
strictly below the old cutoff both before and after the update, the
same IDs remain in the same order. The groups still record all changes
so a later demotion can expose those products. A change touching the
cutoff triggers a refresh because the ID tie break can change the list.

Construction stores one score and one group membership per product.
Each batch takes expected linear work in its number of replacements
before any refresh. The method suits scores shared by many products.
Nearly unique scores require sorting almost as many keys as products.
A large tie at the cutoff requires sorting the entire tied group.

Run `python3 -B check.py` to compare every reply with stable full sorting
for both seeds, interleaved sessions, ties, empty polls, dense changes
and score extremes.
