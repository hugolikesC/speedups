# Retail shelf replenishment queue

A store prepares a 24-item refill list. Each product has a fixed integer
ID and a score equal to its target shelf quantity minus the current shelf
count. A positive score measures a shortage. Extra stock gives a negative
score. The list always contains the requested number of IDs, even when fewer
products have shortages. Ties go to the smaller ID.

## Input and result

`cases(seed)` returns one job containing the initial scores in ID order,
the list length and the batches. A batch contains at most one replacement
score per ID. Apply the entire batch before reading the list. An empty batch
requests the current list.

The synthetic store has 30 aisles with 120 products each. The first of 56
polls opens the list. Small batches combine sales and case refills, merging
repeated transactions on a product. One demand forecast refreshes targets
for all 3,600 products. A later count covers eight consecutive aisles after
a restocking pass. The two refresh positions vary with the seed.

Call `special(initial, k)` once, then `apply(batch)` on the returned object.
Each reply is an immutable tuple. For example, scores 5, 8, 5 and 1 give
the first two places to IDs 1 and 0. Replacing the score of ID 1 with 4
and that of ID 3 with 5 gives IDs 0 and 2.

## Manual implementation

Choose a power of two B at least as large as the product count. The integer
key ID minus B times score sorts in ascending order, with the ID recoverable
from the low bits. This also works for negative scores.

The index keeps all keys by ID and a sorted list of leaders with a reserve
of up to the larger of eight entries and half the requested list length.
The list contains exactly the keys at or below a stored cutoff. A small
update removes an old qualifying key, then inserts its replacement if it
qualifies. Trimming an overflow tightens the cutoff. Removing a leader can
leave a vacancy, but the first k entries remain exact while at least k keys
qualify. If the reserve runs out and fewer than k remain, rebuild from all
current keys. If no change touched or crossed the old visible boundary,
the previous reply is still valid.

The first request and batches touching at least a fifth of the products
also rebuild. A rebuild heapifies a copy and extracts the retained keys,
or sorts all keys if retaining at least a quarter of the catalog. These
thresholds are heuristics. Each update uses only the current batch.

Storage is linear in the number of products. A change inside the retained
list can shift the whole list. Frequent demotions can force repeated
rebuilds, and a long requested list increases both movement and output
costs. Producing a fresh reply takes linear work in k.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare
every reply with a stable full sort and revisit saved replies after
interleaving two independent instances.
