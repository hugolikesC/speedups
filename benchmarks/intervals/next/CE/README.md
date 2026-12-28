# Reuse both sides of an interval split

`make(base, items, scan, join, identity, width=128, states=1)` returns a
standalone evaluator for trusted inputs. It implements `query`, `repeat`,
`replace` and `clear`. The base class is only needed by the checks.

## How nearby requests share work

A cold whole-array query takes one scan. A partial interval shorter than
two blocks also goes straight to the scanner. For longer misses, the
evaluator keeps a running sum of requested lengths. Until that sum reaches
the array length, it only partitions a window if the previous long miss
overlaps at least half of it and the sum covers the new length. This keeps
a first pass over disjoint windows simple.

Small extensions can bypass partitioning. A request with the same start
and input state can append a new tail to the previous answer. A stateless
scan can also prepend a new head. The evaluator tries the same operation
on the two partial edge blocks. No subtraction or reversal is required.

For the complete interior blocks, the highest bit where the first and last
block numbers differ gives a split shared by many nearby windows. Cache
both sides and their ordered combination. For example, block ranges
[3, 13) and [4, 13) split at 8 and share [8, 13) when its input state
matches. Another request for [4, 14) can reuse [4, 8). Recombining two
cached sides needs one join. Unaligned summaries have a separate capacity
limit so that arbitrary pairs of endpoints cannot fill a quadratic table.

Aligned power-of-two spans use their doubled midpoint as a unique key.
Its lowest set bit gives the span length. Fresh stateless interiors split
down to a grain of at least two blocks that increases with request size,
limiting speculative work. Stateful spans normally scan once on a miss.
A sparse edit marks cached ancestors of each touched block for subdivision
on demand. It discards unaligned results only if the edit intersects their
combined block footprint. Changing at least a third of the blocks clears
the range index. The first nonempty edit copies the input tuple to a list.

Every split scans the right side from the left side's outgoing state.
The scanner must obey the ordered split law with absolute offsets and an
associative join with a two-sided identity. Items and contributions remain
opaque. Only object identity can skip an edit. Equal but separately allocated
values may cause extra invalidation.

## Repetitions and limits

Per-position powers use two consecutive copies of the previous power.
Each single step retains its original offset. The selected powers run in
order, always passing along the state. For S states and count c, a cold
repeat needs at most S single-step scans and O(S log(c+1)) power work.
An edit drops the changed position's powers. A clear drops all summaries
and admission history while retaining current data.

For B blocks, the cache budgets together take O(B + S + 1) entries,
including bounded exact-answer caches. Entry size and callback costs
depend on the application. Admission and cache clearing can cost work
without saving scans. A coarse tile can overlap an earlier finer scan, and
edits scattered across tiles can cause extra rescanning. Small standalone
queries still pay dispatch and slicing costs.

Run `python3 -B check.py /path/to/interval.py` with a trusted reference
module. The checks use opaque values, noncommutative traces, edits, empty
and clipped intervals, retained replies and counts through 2⁶³−1.
The diagnostic uses 8,192 items, width 32 and an integer sum. Entries below
are positions sent to the scanner, scanner calls and joins, in that order.

| Requests | Reference | Candidate |
|---|---|---|
| 32 disjoint windows | 8192, 200, 192 | 8192, 32, 0 |
| 96 growing windows | 8912, 286, 966 | 3176, 96, 95 |
| 96 sliding windows | 9344, 289, 853 | 8401, 246, 373 |
| 96 varying windows | 15896, 434, 1047 | 17976, 376, 749 |
| 64 reads with edits outside the window | 7552, 211, 643 | 2722, 1, 0 |
| 64 whole reads with localized edits | 18368, 319, 751 | 18400, 192, 623 |
| 64 whole reads with scattered edits | 18368, 319, 751 | 20352, 253, 623 |

These counts exclude dictionary operations, allocation and invalidation.
