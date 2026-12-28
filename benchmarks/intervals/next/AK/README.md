# Sharing scans across short interval queries

`make(base, items, scan, join, identity, *, width=128, states=1)` accepts
`width` and `states` as keyword arguments. It builds an independent evaluator
for valid, sequential calls. The base class is only used for comparison in
the checks. The caller provides pure, total callbacks, immutable inputs and
answers, an associative ordered join and its two-sided identity. Splitting
a scan must give the same result when the left exit state becomes the
right entry state and each piece retains its absolute offset.

## Reusing endpoints

A repeated request can use an exact cached answer. Different requests can
also share parts. For a split interval, take the highest bit where the
first and last included positions differ. Cut at the first position with
that bit set under their common higher bits. This puts the cut inside the
interval and gives many neighboring intervals the same pivot.

For example, all pairs of starts 40 through 51 and exclusive ends 152
through 163 split at 128. With one state, 144 distinct requests need only
12 left and 12 right scans while the fragments stay cached. More generally,
r starts and c ends at one pivot can use r+c scans and rc joins. A right
fragment has a separate entry for each incoming state actually reached.
All cache keys use integer request parameters. Values stay opaque.

The effective block width W is at least 16. Below half a block, misses go
directly to the scanner. At four blocks or more, round the interior inward
to block boundaries before splitting and scan the two fringes separately.
Whole-array misses initially use a single scan. After each 16 split misses,
fewer than eight hits among the 32 fragment lookups causes a bypass for
the next 64 eligible misses. Exact answer caching continues throughout.
A change of traffic can therefore delay reuse.

## Edits and repetition

A changed batch clears the exact and fragment caches. If it touches fewer
than half the blocks of the last long range evaluated on a miss, the next
miss for that range can build a repair tree. This requires a range of at
least two blocks and at least one affected block. The tree is local to
that interval, including its possibly unaligned start. Every node records
one incoming state and the resulting pair. Edits invalidate leaf paths.
A changed exit state can require rescanning an unchanged neighbor. Dense
edits to the tracked range can discard the tree.

For `repeat`, a power of two composes two copies of the previous power at
the same absolute position, threading state between them. Set bits of the
count select powers in order. Editing a position drops its powers. Writes
run in order and skip identical objects only. `clear()` keeps the current
items and releases all summaries and admission history.

## Costs and checks

Run `python3 -B check.py path/to/interval.py` on the reference evaluator.
The table gives scanner calls, total items passed to the scanner and
join calls, in that order. The callback sums integers. Every result is
checked against direct arithmetic.

| Workload | Reference | Candidate |
|---|---:|---:|
| 144 endpoint pairs | 144 / 16,128 / 0 | 24 / 1,344 / 144 |
| Same grid twice, 288 queries | 288 / 32,256 / 0 | 24 / 1,344 / 144 |
| 80 disjoint ranges | 80 / 8,960 / 0 | 96 / 8,960 / 16 |
| Disjoint ranges then grid, 224 queries | 224 / 25,088 / 0 | 120 / 10,304 / 160 |
| 100 repetitions of the same 37-step request | 1 / 1 / 205 | 1 / 1 / 7 |
| 10 reads of 510 items with 9 single edits | 41 / 1,772 / 87 | 28 / 1,276 / 50 |

The edit case uses width 32 and reads positions 1 through 510 in a
512-item array, changing position 144 between reads. The other cases
use width 128. The disjoint case pays for 16 unsuccessful splits. Even successful
splits need enough avoided scan work to cover lookups, pivot arithmetic,
slicing and joins. Cheap scans, costly joins and frequent edits can lose.
These counts omit dispatch, allocation, cache maintenance and validation.
This evaluator assumes valid calls and omits the reference input checks.

Construction binds three empty LRU caches. They hold at most 4,096 exact
queries, 4,096 exact repetitions and 2,048 fragments. The first edit
batch with writes copies the input to a list. One repair tree costs linear space in
its block count. Releasing cached values on edits or eviction has a cost.
For S states a cold repetition needs at most S one-step scans and
O(S log(count + 1)) power work. Power entries are cleared after a call
exceeds max(8,192, 63S), with at most 63S additional entries during a
call. Entry limits do not bound the size of individual contributions.
