# Reuse post results within the first job

Different keys can yield the same score even if every key appears only once.
The candidate uses two ways to avoid post calls.

* When the ordered score tuple matches the preceding one, the entire answer
  is still valid, including any ranking. A ranked batch of equal scores needs
  no post calls even on its first appearance. Every position must tie.
* When individual scores repeat, a dictionary maps each score to its final
  value. An ordered lookup fills missing entries by calling post. Duplicate
  positions survive. The score stage uses the same method on source keys.

For example, consider two batches of consecutive integers from 0 through 191
and then 192 through 383, scored modulo four. The first batch triggers the
dictionary and the second reproduces the first score tuple. The code needs
384 score calls and four post calls. A direct calculation calls both functions
384 times. This is a call count for that example.

## Deciding when to build a table

Unranked batches below 32 positions go straight through both functions unless
the preceding answer already applies. Larger batches sample adjacent pairs at
regular intervals. If at least one eighth of sampled positions repeat a sampled
key, the stage uses the dictionary. Two hits in an existing table can also
trigger lookup. When two of three aligned positions match the prior batch of
the same length, the stage can index its previously computed pairs instead
of calling the function again for those keys. Otherwise the stage simply maps
its function over the batch. None of these probes calls a callback.

An effective field change clears the source table and disallows indexing
the preceding source pairs, even if the changed field was never read.
The post table remains valid because post depends only on its integer input.
All decisions to reuse a value check the complete key or tuple. A probe can
misjudge the cost but cannot authorize an incorrect result. Ranking visits
indices in ascending order and uses the first maximum, stable heap selection
or a stable descending sort, preserving the earlier index on ties.

## Costs and limitations

With ordinary hashing and fixed integer sizes, mapping and indexing take
expected linear work across all positions plus field setup, edits and callback
work. A table clear can be charged to earlier insertions. Ranking n positions
costs linear work for one winner, O(n log k) for a small heap or O(n log n)
for sorting. Besides replies and fields, storage includes the largest frame,
distinct indexed keys since the last effective change and distinct indexed
post inputs across the job. All tables expire when the call returns.

Periodic data can fool the sample. Two familiar positions can precede many
expensive misses. Dictionary setup can lose to cheap arithmetic, and wide
integers or hash collisions can increase lookup costs. Unrelated field edits
can force unnecessary rescoring. Short unranked batches forgo score comparison
to avoid constructing intermediate tuples.
