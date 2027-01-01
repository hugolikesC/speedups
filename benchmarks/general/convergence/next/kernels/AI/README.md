# Reuse ordered pairs of finite-state transitions

A history supplies an initial state and a sequence of event bytes. Each
event selects a row mapping every possible incoming state to its next
state. Only the final state is observable. This fits a workflow that
replays status changes or a parser that reports its mode at the end of a
record. Different histories can share transition work even when their
initial states and complete event strings differ.

## The reusable operation

For events a then b and state x, store

    pair[a,b][x] = table[b][table[a][x]]

For example, let the rows for a and b be (1, 2, 0) and (0, 2, 1).
The pair ab maps (0, 1, 2) to (2, 1, 0). From state 0, ab ends in 2
and ba ends in 1. Both event order and the incoming state matter.

The row stores all S possible outcomes. A later occurrence needs one
state-dependent lookup for two events. Building a row costs S compositions,
so the implementation limits setup by the number of events still to run.
All storage belongs to one call.

## Choosing the work

Let N be the sum of the input lengths. With one possible state, every
answer is zero. Otherwise, when N is at least 1,024 and at least A times S,
compare each row with itself shifted by one position over S−1 bytes.
Equality means every adjacent entry agrees. Such an event forces a
constant state regardless of the prefix. If any exist, search backward
through at most the last eighth of each history, rounded up. At a hit,
start just beyond it in its forced state. A miss retains the entire
history. Empty remaining histories already have their final states.

Let T be the remaining event count. The budget is floor(T/8) state entries.

* With at most 16 symbols and room for all A² rows of S bytes each,
  construct them directly. The index 16a + b identifies each ordered
  pair uniquely. Take one ordinary step first on odd lengths.
* Otherwise, if T is at least 4,096 and four rows fit, try a sparse
  table. This covers large declared alphabets using few recurring pairs.
  A first occurrence reserves S entries and executes the two original
  transitions. The second occurrence builds the row. Subsequent hits
  reuse it. A direct-mapped directory has 4,096 slots. Each lookup checks
  the entire 16-bit key 256a + b before reusing a slot. At a conflict or
  a new pair that cannot be admitted, stop caching for this call.
* Replay any outstanding events directly. This includes odd tails in
  sparse mode and all events when neither setup condition holds.

## Correctness and bounds

After each step the cursor records the state obtained by the consumed
prefix and points at the first unconsumed event. Constant rows establish
the invariant after prefix removal. Pair composition preserves it by
substitution. Sparse fallback leaves the conflicting or unadmitted pair
unconsumed, with its original incoming state. Both direct and composed
steps therefore preserve the invariant up to the final state.

Dense and direct replay advance four independent histories to the next
completion. Each group consumes the minimum remaining length. In dense
mode each length is even, so a two-byte read always fits. Sparse mode
requires two remaining bytes explicitly. Finished cursors write to their
original output indices. Removing them in descending lane order moves
only an already advanced or still waiting cursor into a vacated slot.
This also drains zero-length tails. The last one to three cursors run
individually. No input is changed, even if several input views overlap.

Row classification compares at most A(S−1) bytes when AS ≤ N. Backward
probes total at most N/8 + H. Each distinct admitted pair reserves S
entries once, and each row is built at most once. Dense replay performs
(T + O)/2 state-dependent transitions for O odd histories. Sparse replay
performs T−R for R pairs answered by a composed row, including direct
fallback in that total. These counts exclude building the rows, reading
event bytes, directory checks and scheduling. For example, 8,192 remaining
events in even histories over four symbols and 16 states require 256
dense entries and 4,096 replay transitions. Overall work is O(N + H + 1)
with the fixed directory size and at most H lane completions.

The bank holds at most 262,144/8 = 32,768 bytes. A sparse slot uses zero
for empty, one for seen once and the byte offset plus two for a built row.
Since S is at least two here, the largest code is 32,768. On a typical
64-bit C ABI the bank, 4,096 four-byte slots, 128 cursors of 24 bytes,
256 dense pointers and 256 reset flags together account for 54,528 bytes
of automatic arrays, counting both alternative paths. Scalar locals and
compiler stack bookkeeping are additional. There is no heap or recursion.

## Limits and checks

A uniform large alphabet can fill the budget or cause an early directory
collision. For example, pairs (0, 0) and (16, 16) share a slot. Reuse
can then be lost for the rest of the batch. Sparse probing also processes
one history at a time, losing interleaving opportunities. Dense setup can
build unused rows, and the larger working set can cost more than a small
direct table. A suffix that converges without an individually constant
event is invisible to the reset check. These counts give no runtime ranking.

Link `check.c` and `kernel.c` as separate C11 translation units. The
checker compares every final byte with a scalar interpreter and guards
the output boundaries. It covers all two-state binary tables and words
through length four, aliased inputs, uneven and empty histories, full
banks, sparse reuse, collisions, budget exhaustion and reset boundaries.
