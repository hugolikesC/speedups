# Reusing the interior of moving intervals

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
implements the four trusted-input operations of the interval API.
The implementation is independent of the supplied base class. Callbacks
must obey the split law and preserve immutable values. The caller supplies
valid arguments and sequential, non-reentrant calls. Validation and cache
diagnostics are outside this implementation.

## When to index

The engine starts with the original tuple and empty dictionaries. A range
key contains both endpoints and the entering state. Exact replies, partial
edges and interiors share a cache of up to 1024 entries. Empty queries
return the entering state and identity.

Let W be the supplied width with a minimum of eight. Misses shorter than
3W go directly to the scanner. Before indexing, a stateless proper subrange
of at least 4W stores its strictly interior block-aligned span and both
edges. This takes at most three scans covering the input once. A subsequent
inward trim may already be cached. A small outward extension can wrap the
previous result with two scans of the added items.

For unresolved long misses, track total length and accumulate intersections
with the preceding long miss since the last edit. Enable indexing once
overlap reaches half the current length or total length exceeds the array
size. These are heuristics. Exact repetitions alone never force construction.

## Disjoint sparse table

For one state, split a requested whole-block span at the highest differing
bit of its first and last block numbers. For example, blocks 5 through 10
split just before block 8. At that boundary, grow only the needed suffixes
to the left and prefixes to the right. Prepend each new left block and
append each new right block. A shared dictionary scans each full block at
most once for this table between invalidations.

The two entries meet without overlap. One ordered join gives the interior
and at most two further joins include the partial edges. No inverse or
commutativity is required. For multiple states the engine caches forward
scans of exact interiors by entering state. Each outgoing state feeds the
next piece. Backward extension would require more state information.

For B blocks, a cold split may construct O(B) entries. Once both sides are
present the interior uses constant expected dictionary work. Across all
split levels the uncapped table would take O(B log(B+1)) entries. The
implementation discards the side lists after exceeding
max(1024, 8 × (1 + number of full blocks)) entries. Leaf scans survive.
Repeated discards can repeat joins. Entry bounds exclude storage within
opaque contributions.

## Changes and repetitions

The first edit batch copies the tuple to a list. Assignments apply in
order, skipping identical objects. Effective edits clear static summaries,
repetition entries and overlap counters. If the same stateless interval
is requested after sparse changes, build a balanced tree just for that
interval. Divide its length by max(W, twice the supplied width) and round
down to get a block count. Require at least two blocks and at most half as
many changes as blocks. Round the block count down to a power of two for
the leaves. An edit invalidates its leaf and ancestors. A later read
rebuilds only missing nodes. Large batches can discard the tree instead.

A repeated item keeps its original offset. Split a count greater than one
at the largest power of two strictly below it. Memoize by index, count and
incoming state. At most one power per level and state plus a logarithmic
chain of remainders are needed per new count. The memo clears after a call
exceeds max(16384, 128 times the state count) entries. Clear drops all
summaries while preserving the current items.

## Checks and limits

Run `python3 -B check.py path/to/interval.py` with the trusted original.
The checks include opaque unhashable values, ordered concatenation, absolute
positions, edits with repeated indices, empty input, saved replies and a
repeat of 2⁶³ − 1 steps. The five-state repeat used five single-item scans
and 366 joins.

These synthetic checks use 8192 items, width 64 and a fresh engine on each
trace. Each triple counts items passed to scanners, scan calls and joins.

| Trace | Requests | Direct items | Original | Candidate |
|---|---:|---:|---:|---:|
| Moving windows | 96 | 403756 | 14892 / 262 / 752 | 14828 / 263 / 280 |
| Dispersed endpoints | 128 | 348525 | 23725 / 366 / 849 | 21104 / 369 / 737 |
| Inward trim | 2 | 15872 | 15872 / 124 / 123 | 8000 / 3 / 2 |
| Stop after admission | 2 | 14000 | 14000 / 2 / 0 | 14000 / 114 / 112 |
| Nearby endpoints | 120 | 957540 | 26148 / 323 / 1418 | 17841 / 169 / 324 |

The two shifted requests in the fourth row end immediately after setup.
No later query uses the new entries. Frequent edits to unrelated positions
can also invalidate useful static work. Cheap callbacks can leave dictionary
traffic, slicing, allocation and release as the dominant costs. Counts
exclude those costs and do not establish elapsed time.
