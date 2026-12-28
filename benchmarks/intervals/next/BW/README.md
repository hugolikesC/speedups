# Reuse unchanged gaps and recurring control states

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
implements the trusted-input interval interface. It accepts the reference
class for compatibility and builds its own index. The engine never needs a
key for an item or a contribution. It uses positions, incoming states and
counts. Only identical item objects can skip a write.

## Range requests

Construction retains the input tuple and creates empty tables. The first
ordinary range miss scans the requested slice directly. A cache holds up
to 1,024 exact range and repetition replies combined. Long ranges can reuse
aligned power-of-two spans with a single incoming state recorded per node.
An unsplit span costs one scan. Sparse writes invalidate the affected
blocks and their ancestors, opening those paths for finer reuse. Changing
at least a third of the blocks discards this tree. The first nonempty
replacement also copies the entire input to a list.

The engine records the windows containing the latest batch of changes.
Up to eight edits can form separate windows, merging nearby positions
when the gap is at most half a block. A larger batch uses its bounding
interval. When consecutive batches have identical windows, a query covering
all of them can alternate new scans inside the windows with saved results
for the gaps. This applies when the windows occupy at most half the query.
A change of windows drops all gap entries. Every real change clears exact
replies and removes transition paths at each changed position. Writes
commit in input order, including duplicate positions.

For example, changing the same two cells repeatedly leaves three potential
gaps. A change on the left may alter the state entering the middle gap.
A saved result is usable only for that exact interval and incoming state.
The original split law therefore gives the same ordered result even for
noncommutative joins. With stable entry states, a warm query needs only
two singleton scans and at most four joins. Varying entry states may force
new searches or scans. The gap cache holds 32 results.

## Repetitions

At one position, the successor of an incoming state is deterministic.
Explore each requested starting state only as far as requested or until
a state recurs. Different paths at the same position share one-step scans.
At the first recurrence, separate the path into a transient prefix and a
cycle. Build the partial cycle products from saved edges in traversal order.
This works without an inverse. For longer counts, compose the prefix,
binary powers of the full cycle and the remaining partial cycle. The last
whole-cycle product including the transient prefix remains available when
only the remainder changes.

With S states and count C, a new path needs at most min(S, C) singleton
scans and O(min(S, C) + log(C + 1)) joins. Learning many different starts
can duplicate long paths. The engine drops its orbit tables when a counter
of path, step and power allocations exceeds max(8192, 8S), checked after
each repetition. Edits can leave conservative charges until that reset.
A path can temporarily add O(S + 63) entries. Clearing the engine drops
all summaries and learning history while preserving the current items.

For B array blocks the tree takes O(B) entries. Sparse invalidation costs
O(log(B + 1)) per affected block plus processing the batch and releasing
discarded entries. A cold range can still scan the entire request. Storage
bounds count references. Large contributions, joins, slices, dictionary
operations and releasing entries can dominate the work.

## Replay and work counts

Run `python3 -B check.py PATH_TO_INTERVAL` with a trusted copy of
`interval.py`. The checks cover opaque unhashable objects, ordered joins
with absolute offsets, independent engines, edit order, cache eviction,
retained replies, empty operations and counts through 2⁶³−1.

Each entry below lists scan calls, item positions passed to scans and
join calls, in that order. Both engines receive the same sum reduction
with 17 cyclic control states and block width 64. These counts exclude
the indexing, copying and dispatch costs described above.

| Operations | Reference | Candidate |
|---|---|---|
| First full query of 4,099 items | 1 / 4099 / 0 | 1 / 4099 / 0 |
| First two edits at position 2,057, each followed by a full query | 66 / 4163 / 71 | 12 / 4166 / 16 |
| Next eight such edits and queries | 8 / 512 / 56 | 8 / 8 / 16 |
| Fresh full query plus ten three-position updates and full queries | 93 / 9926 / 199 | 51 / 8481 / 83 |
| Fresh repetition of 2⁴⁰−1 whole 17-step cycles | 17 / 17 / 733 | 17 / 17 / 94 |
| Same cycle count with 16 different nonzero remainders | 0 / 0 / 608 | 0 / 0 / 16 |
| 512 disjoint eight-item queries, first pass | 512 / 4096 / 0 | 512 / 4096 / 0 |
| Same 512 queries, second pass | 512 / 4096 / 0 | 0 / 0 / 0 |

The first pass over short queries is adverse. It saves no callback work
and pays to store every reply. A stream that never revisits a range, moves
its edits constantly or changes starting states frequently may favor the
simpler scan. The test counts establish behavior on these inputs only.
