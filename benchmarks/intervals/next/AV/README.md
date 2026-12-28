# Reusing both boundaries of short ordered intervals

Use `candidate.make(base, items, scan, join, identity, width=128, states=1)`
with the Interval callback contract. The engine implements query, repeat,
replace and clear directly. It accepts trusted valid inputs and omits argument
and reentry checks. It uses only positions, lengths and integer states for
lookup. Items and contributions can be immutable, opaque and unhashable.

## Short requests

An interval ending at the exclusive bound hi includes positions lo through
hi − 1. The highest bit where those two included endpoints differ identifies
a boundary between them. Clear that bit and all lower bits of hi − 1 to
get the cut. For instance, every start from 32 through 55 paired with any
end from 160 through 183 uses cut 128.

Cache each side by its two positions and incoming state. The left answer
supplies the right input state. Join in that order. Across a grid of A
starts and B ends sharing a cut, one incoming state and S possible states
require at most A + B × S distinct side scans while entries remain live.
There can still be A × B joins. This works for ordered contributions without
an inverse, commutativity or an overlap correction.

Ranges of at most eight items bypass lookup. Other nonempty ranges cache
complete answers. Below two block widths, split only from 48 items up.
Start with 16 credits, spend one when both sides miss and replenish one on
reuse up to 16. At zero, fall back to direct scanning except for one-state
windows of at least 96 items. For nearby moving windows, save the middle
three quarters and scan the two exposed ends on subsequent containment.
A first distant window is retained whole. That path needs no common endpoint.
All thresholds are heuristics.

## Updates and larger requests

A lazy segment tree covers whole blocks. Discover nodes from both ends,
then evaluate them left to right with the partial edges. A broad rewrite
touching at least half the blocks drops the tree and allows one bulk scan
on the next long miss. Sparse edits remove changed leaf paths. A cached
parent always has cached children for its nonempty halves. Edits invalidate
repetition entries at the edited index and discard short answers or retain
only those disjoint from the span of a small batch. Repeated edits commit
in order. Only identical objects are skipped.

Repetitions split at the largest power of two strictly below the count,
retaining the original offset. Memoization needs O(S log(count + 1))
subproblems for positive counts. Each position has a separate table.

The recent map holds up to 1,026 entries, plus one window. Clearing it on
capacity restores the split allowance. Tree and repetition tables each
reset above max(4096, four times the block count, 64 times S) entries at
call completion. Contributions can dominate storage. Clear drops all
summaries and retains current items.

## Checked callback work

Run `python3 -B check.py /path/to/interval.py`. Each trace starts fresh
on 4,096 integers with width 128. Each result cell gives items submitted
to scan, scan calls and join calls, in that order.

| Requests | Interval | Candidate |
| --- | ---: | ---: |
| 576 endpoint pairs from the grid above | 73728 / 576 / 0 | 3072 / 48 / 576 |
| 256 windows of length 128 sliding by one | 32768 / 256 / 0 | 11264 / 512 / 480 |
| 64 disjoint windows of length 64 | 4096 / 64 / 0 | 4096 / 80 / 16 |
| 65 reads of length 192 with 64 alternating endpoint edits | 12480 / 65 / 0 | 6336 / 66 / 65 |

The counts exclude cache probes, allocation, slicing and eviction work.
Cheap native scans can cost less than the added calls and joins. Disjoint
ranges pay for failed probes. Rapidly varying incoming states reduce reuse.
The checks also cover noncommuting joins, saved replies, duplicate writes,
cache pressure, clipped blocks, empty ranges and counts through 2⁶³ − 1.
