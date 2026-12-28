# Reusing ordered reductions at stable boundaries

`make(base, items, scan, join, identity, width=128, states=1)` returns an
independent evaluator for valid interval operations. It uses the supplied
callbacks directly. A scan of adjacent pieces must be equivalent to a scan
of their concatenation when the first exit state enters the second scan.
Offsets are absolute. Contributions can be opaque and the associative
join can be noncommutative. Inputs are trusted and calls sequential.
`query(lo, hi, state)` uses a half-open interval. `repeat(i, count, state)`
keeps position i fixed. Both return the exit state and contribution.
`replace(edits)` copies the item tuple to a list on its first nonempty
batch. `clear()` releases summaries while preserving the items.

The common idea is to find a boundary whose incoming state is known.
That lets a caller reuse a whole ordered reduction on the far side of
the boundary without comparing results or needing an inverse.

## Repeating one position

A transition is specific to its index and entering state. With S states,
a request of at least S steps must revisit a state. Follow the visited
states until reaching an existing route or discovering a cycle. Pick
the repeated state as an anchor. Cache the ordered reduction from each
visited state to that anchor, every prefix from the anchor around the
cycle, and lazily doubled whole laps. Other starts can use the same lap
powers because the route to the anchor is consumed first.

For example, if A leads to B, B to C and C to B, choose B as the anchor.
Seven visits from A contribute the A edge followed by three BC laps.
Five visits from C contribute the C edge followed by two BC laps.
Both end at B. All visits keep the original item offset.

Short requests that lack a route or stop before its anchor use lazy
binary jumps keyed by state and level. A cold long request takes
O(S + log count) scanner and join calls, including at most S one-item
scans. A known route reaching the anchor takes O(log count) joins at
most. The short path has fewer than S steps. One visited cycle can
produce unnecessary suffix work if no other start uses it.

## Ranges and edits

A block tree caches ordered pairs per incoming state. A parent passes
the left exit to the right child. Missing leaves past the end are
omitted. Each node keeps one pair for a single state or up to eight
keyed pairs otherwise. An edit invalidates changed leaves and ancestors.

With one state and no edits since clearing, a partial range can also
reuse a disjoint sparse table. The highest bit at which the first and
last whole block indices differ picks their common dyadic split. Extend
a suffix on the left and a prefix on the right only as needed. After
extension the interior takes at most one join. Scan up to two unaligned
edges. A whole-array request uses the tree.

A change drops the split tables. Two successive edits at the same
position, or two batches confined to the same block, can expose a stable
prefix and suffix for whole-array queries with one state. Save both and
scan only the intervening patch on reuse. A different patch discards
the saved sides. Dense changes drop the tree and defer building it for
one query. Duplicate edits are applied in order. Only identical item
objects are skipped.

With B blocks the tree requires O(B) slots. Static splits can retain
O(B log(B+1)) summaries and cost that many joins to populate. Sparse
tree invalidation walks at most O(log(B+1)) nodes per dirty block,
plus cache release costs. State churn can cause repeated misses. The
implementation bounds exact replies at 512 ranges and 256 counts per
resident position. At most 64 positions retain repetition tables, with
O(63S) entries each for 63-bit counts. These are entry counts. Large
contributions, especially materialized sequences, can dominate memory
and copying. A cold full scan can be cheaper than building the tree.

## Reproducible work counts

Run `python3 -B check.py /path/to/interval.py` with assertions enabled.
The checks use opaque affine maps, offsets, mixed edits, interleaved
instances, retained answers and large counts. Each diagnostic below
starts cold. Cells give positions passed to the scanner and join calls.

| Requests | Original | Candidate |
|---|---:|---:|
| 64 overlapping ranges of 65 four-item blocks crossing one cut | 768 / 504 | 512 / 190 |
| Initial full query plus 24 single-position edits and full queries | 1116 / 288 | 542 / 187 |
| One repetition of length 2⁵⁶ − 1 on a 37-state cycle | 37 / 1962 | 37 / 149 |
| One lap on a 128-state cycle | 128 / 127 | 128 / 253 |

The last case exposes the cost of recording routes. Counts exclude
dictionary lookups, tuple slices, indexing, allocation and cleanup.
These operations remain part of the evaluator.
