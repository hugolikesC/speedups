# Stable top k from block maxima and repeated scores

A job starts with an empty cache. The two opportunities are to evaluate fewer
distinct arguments and to sort fewer positions. They can help independently.
For example, hundreds of requests can refer to the same few products. Even if
each product is different, the display may still need just four positions.

## Evaluation

For batches of 64 through 4096 items, a repetition in the first 32 items
prompts a count of distinct items. Evaluate both callbacks once per distinct
item if at most three quarters of the batch needs work. Expand the results by
looking up each original item in order. The same test on raw scores can save
calls to the second callback even when all input items differ. For example,
256 positions cycling through eight integers require eight first-stage calls
on a cold job. Direct evaluation requires 256. Both return 256 values for
an unranked request.

An equal consecutive batch can reuse its reply. Otherwise, finding the middle
item in the previous batch can trigger a table built from previous results.
An existing table is dropped if it misses all three probes at the start,
middle and end. On a lookup miss, form the set of missing keys and apply the
same three-quarters rule. A mostly new batch falls back to direct scoring.
Tables larger than 4096 entries are discarded after expansion.

These probes only choose a strategy. A cache hit requires exact integer
equality. The callbacks are pure and the watched fields are fixed for a
batch. Any actual field change clears all saved results before evaluation,
even when a callback would have ignored that field. This covers conditional
and repeated reads without tracing. No saved result survives the job.

## Ranking

For one winner, find the maximum and its first occurrence. With at least
32 positions per requested winner, split the final values into consecutive
blocks of eight, or sixteen at 128 positions per winner. Rank blocks by
decreasing maximum, keeping earlier blocks first on ties. Keep the first k
blocks. Each discarded position loses to at least one position in each
retained block. If their maxima tie its value, those tied blocks are earlier.
Thus no discarded position can belong to the top k.

Restore increasing block order before a stable descending sort of their
positions. This preserves ties even among values below the block maxima.
For 1024 positions and four winners, this sorts 64 block indices and at most
64 candidate positions. A full ranking sorts 1024 positions. Every block
still has to be scanned. If all retained peaks tie, the first k occurrences
of that maximum suffice. Successive searches start after the previous hit.

For larger requested fractions use a full stable sort, with a count check
when the first two values tie in a batch of at least 64. If enough maxima
exist, return their first positions directly. Requesting all values with
k equal to zero skips ranking entirely.

## Costs and limits

For n items and a previous batch of p items, probes and table construction
can cost a linear scan of p. Expansion can retry a partial lookup pass.
Evaluation uses expected linear work in n plus the sizes of the tables
visited, excluding callback costs and assuming ordinary integer hashing.
Large integers or many hash collisions can make tables costly. Sorting uses
at most O(n log n) work. Temporary space is linear in the batch and table
sizes, in addition to fields and replies.

The thresholds are heuristics. A unique prefix can hide later repetition.
A shared middle item can cause unnecessary setup for disjoint tails.
Cheap callbacks, frequently changing fields and already ordered scores can
favor straightforward evaluation and sorting. No speed guarantee follows
from the smaller sorts or callback counts.
