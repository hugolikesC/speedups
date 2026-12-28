# Build indexes on reuse and keep them through brief interruptions

Call `make(score, post, initial, k, capacity)` in `kernel.py`, then call
`apply(items, changes)` for each batch. Callbacks must be pure and total.
The processor copies the initial fields and applies replacements before
answering. A plain stream uses `initial=None`. Set `k=None` for ordered
values or pass a positive k for the best k positions.

## When an index earns its keep

For a cold batch, inspect at most 96 positions. If repeats look likely,
count distinct keys and share evaluations when at least a tenth of the
positions are duplicates. Otherwise map directly and save at most the
first C input and output pairs, where C is capacity. An exact repeat of
a saved order can use its tuple immediately. Evidence of overlap in a
different order can promote those pairs to a lookup table.

Keep one group of keys through two consecutive low-overlap nonempty
batches. The third replaces it. A tiny interruption can bypass a large
pending repair. A separate layer uses the same strategy on inputs to
`post`, starting with a batch of at least eight score evaluations.
With C zero, both layers discard all results after each call.

For example, let C be eight. Request keys 0 through 7 sixteen times in
one batch, request keys 40 through 47 once, then repeat the first batch.
For a plain stream this takes 8, 8 and 0 score evaluations respectively
across 264 positions. The first index survives the intervening scan.
This count follows from the algorithm and says nothing about elapsed time.

## Why results stay exact

Sampling only selects a strategy. Every hit requires exact key equality.
The first effective field edit makes all untracked results suspect. On
reuse, discard those results and begin recording which resident keys read
each field. Coalesce edits by field until reuse, including edits in empty
batches. Invalidate every recorded reader of any edited field. A changed
branch must first observe a changed read on the old path. Extra links
from obsolete branches can cause unnecessary recomputation. Retiring a
group clears its links.

Reconstruct replies in input order, including every duplicate. Ranking
uses the first maximum, stable heap selection or stable sorting, always
favoring earlier positions on ties. For the same order, keep the old
ranking if every changed final value lies strictly below the old kth
value both before and after repair. No saved tuple is modified.

## Costs and transfer

For n positions, expected mapping work with ordinary hashes is linear in
n plus edits, invalidation links visited, callback work and recorded reads.
Promotion or retirement can also cost O(C + E) for E stored reader links.
Ranking from scratch costs O(n) for one winner, O(n log k) for small k
or O(n log n) for sorting. Space across calls is O(C + F + E) references
for F fields and at most C times F links, with separate C limits on source
keys and post inputs. Batch workspace can add O(n + C) references. Large
integers and hash collisions can increase costs.

A runtime can defer the reader index independently of its value cache,
paying for dependency tracking only after edits affect potential reuse.
The first such edit can force a full repair. Cheap callbacks, broad edits,
sample bias and competing groups can all make direct evaluation preferable.

Run `python3 -B check.py` with Python 3.10 or later. The hand example and
seeded comparisons check full answers, position ties, changing dependencies,
alternating batch sizes, capacity limits and the integrity of past inputs
and replies.
