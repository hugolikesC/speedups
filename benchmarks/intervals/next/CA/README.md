# Retain both sides of frequently edited positions

`candidate.make` returns an independent evaluator for trusted interval
operations. It takes the supplied callbacks directly. Items and
contributions may be unhashable. Scanning must obey the ordered split
law with absolute offsets, incoming state and an associative join with
a two-sided identity. Inputs and outputs must be immutable, callbacks
pure and calls sequential.

## Replacements

Suppose every block gets a correction in the same column each round.
Invalidating by block alone discards the whole array. This evaluator
learns a narrow interval of edited positions inside each block. It
records the extremes of each edit batch and initially waits for a
second compatible batch. The combined interval must fit in one eighth
of a block. A full leaf scan then caches the two sides separately. A
later edit in that interval can leave both sides available.

Each side records its incoming state. A new middle result can change
the state entering the right side, in which case the right side is
scanned again. Widening the interval discards the side whose endpoint
moved. A distant edit discards both. A split that reused neither side
doubles the waiting period at the next location, up to the block width.
A successful reuse restores the initial waiting period.

Whole nodes of the binary tree retain one incoming state and reply.
A replacement invalidates the leaf and its ancestors. A missing node
ends the walk because every stored parent required its real children.
All edits are applied in order. Only identical item objects can skip a
write. A separate cache of up to 32 exact range replies drops entries
whose intervals intersect edits. For long queries it suffices to test
the first and last edits in each touched block. A range at least two
blocks wide can only clip a block at one end.

## Cold calls and repetitions

Queries shorter than two blocks use the scanner. Initially long misses
also use it until their cumulative lengths would exceed the array size.
If at least half the blocks received edits without a confirmed narrow
interval, the evaluator can bypass tree construction for one large
miss. These choices use only the history observed so far.

Repetitions use a separate per-position dictionary. A power of two
composes two equal runs at the original offset, with the outgoing state
of the first feeding the second. Reading set bits from low to high still
concatenates the specified number of identical visits in order. Edits
discard only the affected positions' powers. A least recently used
policy evicts whole position dictionaries above the entry budget.
Clearing the engine removes summaries and learning history, retaining
the latest items.

For B blocks and D dirty blocks, tree storage is O(B) entries and path
retirement takes at most O(D log(B+1)) lookups. Ordering edit extremes
for range checks costs at most O(D log(D+1)). The first edit copies the
input. A cold repetition of length L has O(S log(L+1)) power entries
for S states, with at most S one-step scans. Between calls, repetition
entries are capped at the larger of 16,384 and 128 times S. These bounds
exclude callback work, variable result sizes and the cost of releasing
cached values.

## Checks and costs

Run `python3 -B check.py PATH_TO_INTERVAL_PY` with Python 3.10 or later.
The checks use opaque items, ordered logs, absolute offsets, interleaved
edits and clears, retained replies and a separate formula for runs up to
2**63 - 1. The following integer-sum checks use 4,096 items and width
128. Triples count positions passed to scan, scan calls and join calls.

| Stream | Supplied evaluator | Candidate |
|---|---:|---:|
| Eight disjoint reads | 4096 / 29 / 28 | 4096 / 8 / 0 |
| Fixed correction sites | 45056 / 11 / 0 | 12544 / 354 / 855 |
| Moving correction sites | 45056 / 11 / 0 | 45056 / 106 / 95 |
| Mixed ranges and repeats | 12252 / 32 / 176 | 2042 / 4 / 28 |

Both correction streams read the entire array initially and after
each of ten revisions affecting one position in every block. Fixed
sites cost three complete scans by volume, then eight passes over
32 positions each. Avoiding the other 32,512 positions must justify
343 extra scans, 855 joins and index maintenance. Moving the sites
every two revisions avoids no positions and incurs extra work.
The mixed stream asks for the same range and repeated item twelve
times, with unrelated writes followed by a final overlapping edit.

The counts exclude dictionary maintenance, slicing, allocation and
cleanup. Short-lived locality, frequent changes of incoming state,
cheap scans or expensive joins can all favor direct scanning.
