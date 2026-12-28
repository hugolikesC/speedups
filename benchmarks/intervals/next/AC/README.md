# Reusing a complete cycle across starting states

This evaluator handles trusted, sequential calls to `make`, `query`,
`repeat`, `replace` and `clear`. The scanner must be pure and respect
splits at the correct absolute offset. Contributions must admit associative
ordered joins and a two-sided identity. Only integer states and positions
are used for indexing. No comparison of items or contributions is needed.

## Repeating a position

At a fixed index, each incoming state has one successor and one contribution.
Cache only observed steps. Short runs of up to five visits use those steps
directly. For longer runs, trace until the request ends, a known path is
reached, or a state recurs. A recurrence proves a cycle. The states before
it form a path into that cycle. Folding backward records the distance,
entry phase and ordered contribution from each transient state.

Choose one orientation per discovered cycle. An arbitrary starting phase
can finish its current lap, take whole laps starting at phase zero, then
take a prefix. These pieces must stay in that order. For example, a cycle
with contributions A, B, C visited eight times starting at B produces
BC followed by ABC twice. The stored powers always use ABC. Rotating a
product would generally give the wrong answer.

Build prefix products once and extend the suffix table only on demand.
Double the whole-lap contribution only as far as needed and join the
powers selected by the lap count. Other phases share those powers.
A run ending inside a path or strictly inside a rotated lap can still
cost one step per requested position.

For S reachable states and count C, a cold call scans at most min(S, C)
singletons and uses O(min(S, C) + log(C + 1)) work with unit-cost callbacks.
There is no need to populate a state table at each doubling level. The
bound is sublinear in C for fixed S. An unseen path with no recurrence
may require all C steps. Repeated unfinished paths, short calls and many
different indices can favor simpler methods.

## Editable ranges

Cache up to 64 exact range replies. Long misses of at least two block
widths accumulate their lengths. A single pass through disjoint ranges
cannot trigger indexing. Once demand exceeds the array length, a
single-state reduction admits a lazy tree. For multiple states, first
scan to the next block boundary and look for an exact cached suffix.
Only a second miss at the same boundary and reached state admits the tree.
Disjoint state trajectories can therefore avoid building it.

The tree keeps one incoming state and reply per node. Combine aligned
nodes left to right, scanning partial edges directly. A changed trajectory
can rejoin a stored suffix. Alternating states can also evict useful work.
Cold construction uses O(B) slots for B blocks. With matching cached nodes,
a query needs O(log(B + 1)) nodes and up to two edge scans.

Edits commit in order, invalidate repetitions at changed indices and clear
exact range replies. Sparse edits retire ancestor paths or reduce the
unindexed demand estimate. Changes touching at least a quarter of all
blocks discard the tree and its admission history. The first edit copies
the input tuple to a list. Clearing retains the current items.

At most 64 repetition indices are resident. Each stores at most one step
and route per reached state, 64 recent requests, and per cycle up to 63
powers and 32 whole-lap results. These bounds count entries. Large
contributions can dominate both storage and joining costs.

## Differential checks

Run `python3 -B check.py path/to/interval.py` with the reference module.
Checks include opaque traces, absolute offsets, empty ranges, duplicate
edits, saved answers and all rotations of a 97-state cycle. The counting
example combines length, sum and position-weighted sum in order.

| Input | Reference scans / joins | Candidate scans / joins |
|---|---:|---:|
| Cold cycle, 2⁶³−1 visits | 97 / 5,614 | 97 / 180 |
| Twelve distinct starts that stay distinct | 364 / 352 | 23 / 11 |
| Twelve starts converging after one item | 44 / 92 | 13 / 11 |

The last two rows use full 257-item ranges with width eight. In the
adverse row both engines scan all 3,084 items. Direct execution would
need just 12 scans and no joins. In the converging row both engines
scan 594 items. Callback counts exclude dispatch, allocations, table
lookups, maintenance, tuple copies and the cost of individual callbacks.
