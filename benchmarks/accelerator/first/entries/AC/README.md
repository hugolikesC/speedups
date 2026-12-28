# Suppress duplicate calls at either stage

A job starts with empty tables. The first frame supplies all the evidence used for its own decisions. For example, consider four repetitions of the integers 0 through 15, a score equal to the remainder modulo two and a final value of seven minus the score. The first frame needs 16 score calls and two post calls for 64 positions. Its three leading positions are 0, 2 and 4.

## When to share work

For eight or more positions the loop builds a set of source keys, reusing the set if the order stays the same. If the distinct keys missing from the table number at most half the positions, it evaluates just those keys. An item getter reads the completed table in the original order, including duplicates. Otherwise the loop evaluates positions directly. A direct result can seed the source table later if a different request overlaps it while fields remain unchanged.

The second stage makes its own decision when it receives at least twelve scores. It counts distinct raw values still missing from its table and uses the same half-batch rule. This helps when different inputs produce the same intermediate integer. Both thresholds are heuristics. Small batches can avoid building either index.

## Why the result is exact

All replacements apply before evaluation. Any effective edit discards source entries, even if the changed field was irrelevant. This handles changing branches without recording dependencies. The post table remains valid because its only input is the exact raw integer. All tables belong to one call.

An unchanged request with unchanged fields can replay its reply. Equal ordered final values also imply the same ranking. A constant input ties everywhere. For a small requested prefix, enough copies of the maximum let the loop collect winning positions in order using successive searches over disjoint intervals. Otherwise a stable descending sort preserves increasing position within ties.

## Costs and limits

With ordinary integer hashing, the sets, lookups and output assembly take linear work across the job, apart from callbacks and sorting. Fallback sorting takes up to O(n log n) for a frame of n positions. The loop retains field values, source entries since the last effective edit, admitted raw values for the job and a previous frame. Temporary sequences scale with frame size. Very large integers can increase hashing and comparison costs.

Nearly unique inputs with cheap callbacks can spend more on sets and intermediate tuples than they save. One shared key can prompt indexing a large previous frame. Frequent field changes erase source reuse, and a sparse maximum can cause a scan followed by sorting.
