# Sharing ordered interval folds and repeated transitions

`candidate.make` implements the trusted-input subset of the Interval API.
It accepts the original class for compatibility and implements all four
operations locally. The caller supplies immutable items, valid bounds,
integer states and pure callbacks obeying the split law. Calls are serial
and non-reentrant. The evaluator neither validates inputs nor handles
recovery from interrupted calls.

## Ranges

The first whole-array request can use one scan. Short ranges also go
straight to the scanner on a miss. A bounded dictionary holds exact
range replies, including their incoming state. Queries with multiple
possible states use this path throughout. No block can then be assumed
to have the right incoming state just from its position.

With one possible state, the engine admits a block index after long misses
cover a cumulative array length. A first full scan also supplies that
credit. Each block is at least the requested width and 16 items long,
apart from the clipped last block. The width grows if needed to keep
at most 8192 blocks. Two policies share the same block contributions.

* On stable data, use a disjoint sparse table. For the first and last
  whole blocks of a query, the highest bit where their indices differ
  selects a midpoint. Extend suffixes leftward and prefixes rightward
  from that midpoint only as requested. They partition the interior
  exactly. Attaching the partial edges in order needs at most two
  scans and three joins once the two sides exist. A bounded endpoint
  cache also retains a side with its partial edge for that midpoint.
* After changes, use an iterative reduction tree for whole queries
  and overlapping ranges. Rescan only touched blocks and join each
  affected parent once. Once the paths meet, propagate a single index
  upward. Carry an unmatched child unchanged. A range consumes maximal
  aligned subtrees in order plus its two edge scans. A whole request
  can read the root.

If one block keeps changing, defer repairing its path. Retain the
new scan separately. Cache the ordered folds strictly to either side
by their outer block boundaries. A window containing the changed
block joins those sides around its new value, with at most two joins
for an already covered interior. Ranges excluding the block cannot
use any stale ancestor. A change elsewhere retires these side summaries
and leaves both paths marked for repair.

Replacements commit in order, skip identical objects, retire window
answers and discard the disjoint table. The first edit copies the item
tuple to a list. Touching half the blocks drops the tree and resets
admission. After a change, disjoint summaries wait for a volume of long
partial misses equal to the array length times the bit length of the
block count. This avoids repeatedly rebuilding them between edits.

For B blocks the reduction tree takes O(B) records. A sparse update of
d blocks requires at most d scans and O(d log(B+1)) joins after setup.
Across an unchanged version, the disjoint table adds at most O(B log(B+1))
joins and records. Cold construction still reads the entire array.
Clearing or invalidating summaries also pays their reclamation cost.

## Repetition

A single item at its original offset defines a deterministic transition
on S states. Short requests use binary lifting. An explicit stack builds
only missing powers, carrying the left half's final state into the right.
The same one-step results seed the long-request path.

More than S visits guarantee a repeated state. Follow new edges until a
known path or cycle appears. For each visited state store its distance
and ordered contribution to a shared cycle anchor. Build the contribution
of each proper cycle prefix and double the whole cycle on demand. A
request reaching the anchor joins its path, complete laps and final
prefix. A request ending earlier still uses the short path. This order
also works for noncommutative joins and makes no use of an inverse.

A cold long walk costs O(S + log(count)) work in logical operations.
Further walks using that route need at most logarithmic work. Short
powers can occupy O(S log(S+1)) entries per item. Edits drop affected
items' tables. A soft budget of max(8192, 12S) new records triggers a
reset on the next repetition miss. One call can exceed this budget.
Exact repeat and window caches hold at most 1024 and 256 replies.
The endpoint cache clears at 1024 entries before adding up to two more.
All caches are per engine. Storage bounds count entries, so large
contributions may still be expensive to retain, combine or release.

## Replay and limits

Run `python3 -B check.py /path/to/interval.py` with Python 3.10+.
Tests include opaque unhashable values, a noncommutative position
moment, all three-state maps, huge counts, edits with duplicate
positions, independent instances, clearing and retained answers.

Each triple below counts scanner calls, items handed to the scanner
and join calls, including construction and the first answer. The
comparison uses the original Interval and the same callbacks on both
sides. These are logical counts without a pricing model for hashing,
allocation, tuple copies, Python dispatch or callback bodies.

| Scenario | Answers | Original | Candidate |
|---|---:|---|---|
| All starts of a 31-state cycle, each repeated 2^51 − 1 times | 31 | 31 / 31 / 3100 | 31 / 31 / 444 |
| Long windows over 8192 items | 192 | 443 / 39710 / 1579 | 406 / 37713 / 592 |
| Whole array with 24 single edits | 25 | 88 / 19328 / 201 | 88 / 19328 / 201 |
| Two ranges after each of 32 edits to one block | 64 | 220 / 31104 / 869 | 222 / 31360 / 353 |
| Stop after the first three long windows | 3 | 62 / 15345 / 66 | 69 / 16241 / 61 |

The mixed job still scans two extra blocks during admission.
The short job pays for leaf coverage with little opportunity to reuse it.
Multi-state windows with changing endpoints may repeatedly require
full scans. Small jobs, wide contributions and rapid changes can favor
simpler implementations.
