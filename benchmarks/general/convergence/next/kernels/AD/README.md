# Proving that a history ends inside a small closed set

A finite event table may have several permanent modes. Within each
mode an event can determine the final state even though the same
event gives different answers in other modes. A suffix test over the
whole machine then fails. A short, exact prefix can tell us which
subset of states matters.

The kernel accepts arbitrary deterministic transitions on 1 to 256
states. Each event selects one table row and the current state selects
a byte in that row. Only the final state of each history is requested.
The implementation needs no structure supplied by the caller beyond
the table, starting states and event histories.

## Example

Take two event rows and start at state 0.

| Event | From 0 | From 1 | From 2 | From 3 |
| --- | --- | --- | --- | --- |
| A | 1 | 2 | 1 | 3 |
| B | 2 | 1 | 1 | 3 |

After A the state stays in {1, 2} forever. Inside that pair B forces
state 1 and A swaps the states. Any history starting with A and ending
with BA therefore ends in 2, regardless of the intervening events.
State 3 would stay in 3 throughout, so no suffix of this machine can
synchronize all starting states.

One test uses 4,094 copies of A followed by BA. The whole-machine test
uses 32 transition lookups, the prefix uses eight, the closure proof
uses four and the last two events use four. That gives 48 transition
lookups for this example versus 4,096 for direct replay. This count
excludes setup, event reads, control flow and result handling.

## Establishing the possible states

Empty histories return their initial states. A one-state machine always
ends in zero. Histories shorter than 128 events use direct replay.

For longer histories the kernel first tries the last eight events on
the full state set. Two-state machines use the pair rule below directly.
After a failed suffix proof, execute the first eight events and retain
their exact state q. If the remaining length is at least 16 times the
alphabet size, try to enumerate the states reachable from q under any
event sequence. Reuse a completed exploration for the same q within
the batch.

The exploration starts with q and adds every successor under every
event. If it finishes, induction on the unknown middle shows that the
state entering any later suffix belongs to the set. Discovery of a
ninth state cancels this shortcut. A missing or abandoned exploration
leaves the full state set as the safe bound.

* A closed singleton already gives the answer.
* In a closed pair, label q by zero and the other state by one. Every
  event is a swap, an identity or a constant on this pair. Read events
  backwards, accumulating the parity of swaps. At the first constant,
  combine its value with that parity and stop. If none occurs, the
  initial pair label is zero. The implementation XORs the image of
  label zero before testing equality of the two images, which handles
  the constant and permutation cases in the same step.
* For larger sets try a suffix of one sixteenth of the original length,
  rounded down and capped at 192 events. A strictly smaller closed set
  can also justify a fresh eight-event test first.

## Proving suffix agreement

Four initial trajectories can disprove agreement immediately. For up
to four states they cover the whole set. For five to eight states the
first and last four together cover it. Agreement on any smaller sample
alone is insufficient.

Larger sets always represent the full machine. After the sample agrees,
a constant event row anywhere in the suffix proves convergence. Comparing
the row with itself shifted by one byte checks every adjacent equality.
The result of this test is cached per event only within the call.

Otherwise propagate the full set through the suffix, dropping duplicates
at each step. A separate byte stamp for each destination records whether
it has already been emitted in the current round. Round numbers run
from 1 to at most 192. In-place compaction is safe because each input
generates at most one new entry. A singleton at any round implies a
common final answer by determinism. One of the sampled paths has already
computed that answer through the end.

This last proof is limited to half the original history length in
transition lookups across both attempts. A disagreement, exhausted
budget or inconclusive test leads to exact replay from the retained
prefix state. Unresolved histories run four at a time to the shortest
remaining length. Finished lanes write to their original slots and
remaining jobs fill the gaps. The last few histories run individually.

## Costs and limitations

For total history length N, batch size H, state count S and alphabet
size A, work is O(N + H + SA) for byte states. Each attempted
exploration reads at most 8A transitions and is admitted only when
the history covers that cost. Each event's constant-row comparison
uses at most S minus one bytes once per call. Reverse pair scans are
linear in the distance to the last forcing event, potentially the
entire remaining history. The largest simultaneous local arrays need
3,328 bytes plus 128 times the size of a job descriptor. With a
24-byte descriptor this is 6,400 bytes before scalar locals and call
overhead. No input or cache survives the call.

A permanent operating mode with a small internal state machine can
benefit from the restricted proof. Permutations, rare late convergence,
large reachable sets or a mode entered only after the sampled prefix
can add work before a full replay. The pair rule can read two table
entries per event. These tradeoffs depend on the actual histories.

## Checks

Link `check.c` and `kernel.c` as separate C11 translation units. The
deterministic check compares every output byte with a serial loop and
checks guards around the writable region. It covers all binary-alphabet
tables on two and three states, all binary words through length six
on two states, small closed classes, misleading sample agreement,
convergence without a constant row, mixed and maximum lengths, repeated
streams, aliased input storage, empty inputs and fresh calls with
changed tables.
