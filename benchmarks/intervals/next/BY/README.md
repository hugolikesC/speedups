# Cache the gaps between repeated edits

A full report often changes at a few positions each time. If the same
positions keep changing, the spans between them can be reusable even when
neither end falls on a tree boundary. Examples include a dashboard with
frequently updated fields, a changing shortlist and a sequence of state
transitions with a few editable steps.

Use `candidate.make(base, items, scan, join, identity, width=128, states=1)`
with the interval API. The implementation is independent of the base class.
It assumes valid sequential calls, pure callbacks, immutable items and
results, and the exact split law. Joining consecutive scans must equal
scanning the whole piece with the same initial state and absolute offsets.

## How it works

Construction retains the initial tuple. A first full read of more than one
block normally scans the leaves from left to right, then builds a flat
binary tree from the bottom up. Each node stores its last incoming state
and complete reply. The first real edit copies the tuple to a list. Edits
run in order, skip identical references and invalidate the edited leaves
and their ancestors. A missing summary stops invalidation because building
an ancestor required building that child. Retiring at least half the leaves
in one batch discards the tree. Dense changes can select a direct full scan.

Between full reads the engine records changed positions. Two successive
nonempty edit sets can establish a partition when the same sparse positions
recur or both sets fit in a window at most a quarter of a block and a quarter
of the array. The sparse rule accepts at most a quarter of the array and
requires fewer than half as many edits as blocks, except for a single edit.

The partition alternates writable runs with fixed gaps. The first pass
fills the gaps from the tree or raw scans. Later reports rescan writable
runs and reuse a gap only if its incoming state still matches. An edit
outside the writable runs retires the partition before its next use.
Every piece receives the previous piece's outgoing state, and contributions
are joined in order. This gives the split law by induction without testing
any contribution for equality. Ordinary ranges can still use the tree.

For h writable runs covering m positions, a full read with matching gap
states visits m scanner inputs and makes at most 2h joins. Forming a new
partition includes sorting its writable positions and filling the gaps.
Both can cost more than repairing the old tree if edits move. New incoming
states can require reading the whole array. The tree takes O(B) slots for
B blocks, plus O(n) worst-case edit tracking and up to 64 recent ranges.
The engine also retains the last full reply. These bounds exclude the
contents of callback results.

Repetition uses independent powers at the original item offset. Each
doubling feeds the first half's final state into the second half. Only
reached states get rows, with at most 63 powers per state per item. Up to
16 items retain powers and up to 64 exact replies each. A cold count c
takes O(S log(c + 1)) work for S states apart from callback costs. An edit
drops that item's powers. Clearing releases all summaries and preserves
the current data.

## Reproducible work counts

Run `python3 -B check.py PATH_TO_INTERVAL_PY`. The checks include
unhashable opaque objects, ordered joins, absolute positions, partial
ranges, duplicate writes, changing states, retained answers, clearing and
a finite permutation oracle for counts through 2^63 − 1.

The sum example uses 4,096 items and width 64. Each row includes one cold
full read and two full reads after each edit batch. The second unchanged
read incurs no scanner or join calls. Columns show scanner inputs, scanner
calls and joins in that order.

| Schedule | Reference | Candidate |
|---|---:|---:|
| Cold read alone | 4096 / 1 / 0 | 4096 / 64 / 63 |
| 16 edits at one position | 9152 / 80 / 153 | 4238 / 82 / 105 |
| 16 batches at three fixed positions | 11072 / 110 / 288 | 4522 / 118 / 183 |
| 16 edits moving every second batch | 9152 / 80 / 153 | 5568 / 102 / 191 |
| Four batches touching every block | 20480 / 5 / 0 | 20480 / 68 / 63 |

At one fixed position the candidate visits 4,096 items initially, 64 on
the first repair, 64 on partition setup and one on each of the remaining
14 repairs. Dense edits save no scanner inputs. These counts omit Python
dispatch, copies, indexing and teardown, all of which occur inside the
implementation. They do not establish an elapsed-time advantage.
