# Reusing reductions on either side of a changing boundary

`candidate.make` implements the four trusted operations `query`, `repeat`,
`replace` and `clear`. It uses the supplied block width and state count
and ignores the reference class argument. Items and contributions
remain opaque. The scanner must be deterministic and respect splitting at
any absolute offset. Joins must be associative with a two-sided identity.
Calls are sequential and inputs are valid. All caches belong to the engine.

## Local edits and changing ranges

The first range miss scans directly. Long queries can then assemble
aligned power-of-two blocks, passing each outgoing state to the next
block. Partial ends use the original scanner. A block summary is valid
only for its recorded incoming state. A write drops the affected leaf
and its ancestors. All ancestors require their child slots, so deletion
can stop at an absent slot. A batch touching at least half the blocks
drops the block index. The first write copies the input tuple to a list.

When two nearby edit batches precede the same long query, keep the
unchanged prefix and suffix around a narrow editable interval. Include
some slack for motion, capped at one block in total. A write outside
that interval retires it immediately. If it moved before a second use,
require a third nearby batch for the next attempt. This adapts to a
change in edit location without learning a distribution of past writes.

For a repeated one-position edit, subsequent queries need one item scan
and at most two joins when the suffix receives the same state. If that
state changes, evaluate the suffix from its new input. This can require
scanning the whole suffix. Multiple replacements are committed in order.

For a single state, a read burst can instead use a lazy disjoint sparse
table. The highest differing bit of the outermost complete block indices
selects a split. Grow suffixes to its left and prefixes to its right,
always joining in source order. Once both sides are available, one join
covers the interior. Partial ends still require work.

Admission starts on the third uncached long query since a write. For a
split with `a` blocks to the left and `b` to the right, covering the sides
separately takes popcount(a) + popcount(b) aligned pieces. Bank that
count minus two on expansion requests. Each new stored endpoint spends
one unit. If the balance falls short, use the block tree. This is a
heuristic for whether construction is worthwhile. Writes discard these
tables and the bounded cache of 128 exact range replies.

## Repeated items

For each position, follow the deterministic transition from the requested
state, remembering one-step results at the original offset. The first
return to a visited state identifies a cycle. Cache one cycle's ordered
prefixes and lazily grow suffixes back from its start. All rotations share
powers of the same full cycle. From another phase, finish the partial turn
first, then compose whole turns by doubling and finally a prefix. Runs
too short to reach the chosen boundary follow individual steps. No term
is subtracted or commuted. A write at that position drops its entire
transition cache.

For S states and count C, a cold walk needs at most min(S, C) single-item
scans and O(min(S, C) + log(C + 1)) joins. This bound assumes bounded
contribution costs. With a large state space even a long run can encounter
a new state at every step. Per touched position, four recent starting
paths and all discovered cycles use O(S) entries plus up to 63 powers per
cycle. For B blocks the sparse table uses O(B log(B + 1)) entries. Each
of fewer than 2B aligned tiles admits at most max(4, floor(8192/B))
states for nonempty arrays. Clearing caches also costs work.

## Reproducible checks

Run `python3 -B check.py /path/to/interval.py`. The checks use ordered
traces, finite function composition, duplicate writes, saved answers,
empty intervals and large runs. Each triple below counts scans, items
passed to scans and joins over a complete cold stream.

| Stream | Requests | Reference | Candidate |
|---|---:|---:|---:|
| Three shifts of ten edits | 30 | 93 / 4992 / 231 | 101 / 4312 / 151 |
| Ranges across one split | 96 | 65 / 3168 / 545 | 65 / 3168 / 241 |
| One run of 2⁶³ − 1 steps | 1 | 23 / 23 / 1249 | 23 / 23 / 129 |
| Five rotating starting states | 25 | 19 / 19 / 246 | 19 / 19 / 197 |
| Three reads between writes | 30 | 74 / 4384 / 262 | 74 / 4384 / 242 |
| Seven incoming states | 32 | 497 / 16928 / 705 | 497 / 16928 / 705 |
| Moving after every two edits | 30 | 93 / 4992 / 231 | 96 / 5024 / 237 |

Each edit in the first and last rows is followed by one full query.
Moving after two edits can strand the newly built prefix and suffix.
Short queries, frequent invalidations and changing states can also make
bookkeeping a net cost. The counts exclude dispatch, slicing, allocation,
eviction and the internal cost of each callback.
