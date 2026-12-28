# When hidden edits undo one another

A first-match search can keep a heap of positions that need another test
after the current winner disappears. Its peak size can reflect the whole
history of edits even when only four hidden cells differ at any instant.
Temporary carrier offers, tentative meeting moves and cancelled production
orders all exhibit this pattern.

## Reversing edits in groups of four

Let w be the predicate width, respectively 1, 2 or 3. Start with 129w
cells and no match. Make position zero win by editing the first cell.
Then visit cells 128w, 127w, down to w in groups of four. Activate the four
cells in each group and restore all four in the same order. Finally withdraw
the winner at zero. Every intermediate first answer is zero.

For example, set a three-day quota of six and start with daily loads of two.
Raising day zero to three creates the first hit. Raising day 384 to three
creates three later hits at starts 382 through 384. Restoring the original
load removes all three. Their positions stay in the heap.

The initial scan reached the end. The update at cell jw affects exactly
the w starts from (j − 1)w + 1 through jw. These blocks are disjoint and
lie strictly between the winner and the frontier. The code queues all of
them, keeps the marks through the reversals and removes them only after
the final withdrawal. At that point every test fails. The following counts
follow from these disjoint ranges and the queue rules. The audit independently
checks the union of the affected positions.

| Job | Cells | Writes | Distinct queued starts | Failed tests on final recovery | Writes passed by filter |
| --- | ---: | ---: | ---: | ---: | ---: |
| Offers | 129 | 258 | 128 | 128 | 2 |
| Rooms | 258 | 258 | 256 | 256 | 2 |
| Quotas | 387 | 258 | 384 | 384 | 2 |

With P hidden cell activations there are wP heap pushes and wP pops. After
k activations the first insertion for the next cell is a new minimum.
It moves up from depth floor(log₂(wk + 1)) in a binary heap. Those
insertions alone require order P log P comparisons as P grows. This is
a case where the stated logarithmic maintenance bound matters even though
the number of predicate evaluations stays linear.

## A tested shortcut

The audit includes a conservative filter around the unmodified evaluator.
When start zero passes, a write at or beyond w cannot change that answer.
The filter records the corresponding reply index and tracks which hidden
cells differ from their last committed values. When the set becomes empty,
the entire intervening block can be dropped. Every output in it was zero
and the next visible operation sees the exact same sequence.

Before a write touching the winning window, the filter forwards any
unresolved changes in original order. This preserves appointment order
even during replay. A hidden suffix needs no replay when the only public
output is the history of first matches. Gathering by the recorded indices
restores every answer, including duplicates. In all three reversal jobs
the filter retained only the first and last writes. Its pending set peaked
at four cells and the evaluator needed no hidden queue entries.

The filter adds a pass, a map of committed changes and an answer index
per output. Short runs with few reversals can lose. For integration, an
evaluator that already knows a winner h could defer writes at or beyond
h + w. No such write overlaps any start through h. Preserve older queue
entries, discard fully reversed blocks and flush unresolved edits before
touching that prefix. This also fits an editor that checks the first
incompatible pair of adjacent operations while a user previews later
changes. The argument needs stable positions, pure local predicates,
exact value equality and no externally visible side effects from writes.

## Checks

Run `python3 -B audit.py trial.py improved.py` with the reviewed modules.
An independent oracle constructs each version as a tuple and scans whole
windows. The audit compares direct recomputation, the sparse queue and
the filtered queue with that oracle. It checks complete reply tuples,
plain integer types, order and retained answers.

For each predicate the checks exhaust all binary initial states on three
cells and every ordered triple of writes to them. Longer examples permute
five activations with three withdrawal orders. Further checks cover empty
and undersized inputs, both sides of the storage threshold, large integers,
strict versus inclusive boundaries and the reversal jobs. All 6294 jobs
agreed over 33598 answer positions. The checks establish no runtime
comparison or correctness guarantee for arbitrary histories.
