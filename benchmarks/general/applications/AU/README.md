# Retail refill queue

A store refreshes a list of 30 items for the next refill round. Each item
has a stable zero-based ID. Its score is the target quantity minus sellable
units on hand. Larger gaps come first, with lower IDs first on ties. An
item above target has a negative score. The queue always contains exactly
the requested number of IDs, even if some have no shortage.

For example, two items with gaps of four units appear in ID order. When
one receives a six-unit carton its gap becomes −2. The next ranking also
includes any other changes in that delivery manifest.

## Inventory feed

Each seed generates 3,600 items and five trading days. Each target is two
to six cartons, with two to twelve units per carton. Initial stock ranges
from zero through one carton above target. Each day has eight batches.

1. Opening deliveries bring a sample of below-target items up to target
   or slightly above it, in whole cartons.
2. Staff recount 80–120 items.
3. A read-only queue refresh makes no stock changes.
4. Online orders reduce stock for 6–18 items.
5. Another order feed covers 10–22 items.
6. Customers return one or two units for each of 4–12 items.
7. At closing, checkout totals post for 900–1,500 items.
8. A final recount adjusts 120–200 items.

Each sale removes at most one carton of units, with stock floored at zero.
Recounts can change stock by up to two units or confirm an existing value.
Every batch reports absolute replacement scores, with each ID at most once.
The feed models clustered posting times and omits backorders and prices.

## Manual implementation

The constructor groups IDs by score. Each update moves changed IDs between
sets, dropping empty sets. It retains the previous answer if every changed
ID ranks below the old cutoff both before and after its edit. The old top
items then remain unchanged and no outsider can displace them.

Otherwise the implementation visits scores in descending order and sorts
the IDs in each visited group until the queue is full. It rebuilds the score
order only when needed after a group appears or disappears. Each reply is
an immutable tuple.

Setup takes expected linear work and the live groups hold one membership
per item. Each edit uses expected constant dictionary and set work. A fresh
score ordering sorts all distinct scores, and even one large tie group may
require sorting every ID. The implementation accepts arbitrary legal scores
without allocating a table indexed by their numeric range.

Run `python3 -B check.py` here with Python 3.10 or later. The checks use
stable full sorting after every batch, interleave separate instances and
recheck earlier replies after later edits. They include both seeds, full
replacement, boundary scores, ties and queues of length one and full size.
