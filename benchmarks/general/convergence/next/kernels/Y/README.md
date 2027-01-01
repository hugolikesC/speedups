# Retiring state candidates before scheduling history tails

For each history the kernel returns only its final state. An event byte
selects a transition row and the current state selects a byte in that row.
If every possible state at a cut leads to the same state a few events
later, the entire history before the cut can be omitted. The kernel checks
for this agreement and schedules the remaining work in independent lanes.
All preparation belongs to one call.

## Example

Take four states, with three event rows in state order.

| Event | 0 | 1 | 2 | 3 |
| --- | --- | --- | --- | --- |
| A | 0 | 2 | 2 | 0 |
| B | 3 | 0 | 3 | 1 |
| C | 0 | 1 | 2 | 3 |

Consider a single history of 120 arbitrary events followed by A, B and
six copies of C. The eight-event probe begins with all four states. A
leaves only 0 and 2 as possibilities. B takes both to 3. The final six
events preserve 3. The implementation uses eight candidate transitions
and six tail transitions for this example, compared with 128 transitions
for direct execution. Neither A nor B is a constant row.

## Why a history can be shortened

When the batch covers enough events to justify inspecting the table, the
kernel identifies constant rows and checks whether every row is either
nondecreasing or nonincreasing. Comparing a row with its one-byte shift
tests equality of every adjacent pair. A bounded search back from the end
can therefore recognize an event that overwrites every previous state.
Its output becomes the entry state for the remaining suffix.

For a longer remainder the kernel tries a cut near the end. There are
two ways to establish agreement.

* A composition of nondecreasing or nonincreasing maps on a chain is
  itself monotone in one direction. Its two endpoint values bound all
  intermediate values. Once the endpoints meet, their common value is
  exact. The direction may change from one event to the next.
* Otherwise the kernel starts with all possible states. Above four
  candidates, it first tries the endpoints as a rejection test. If they
  disagree at the end, the probe cannot certify that cut. Agreement alone
  is insufficient. For instance, the row (0, 1, 0) preserves the middle
  state even though its endpoint values agree.

For the general proof the live array initially lists all states. After
each event, its distinct images are exactly the possible new states.
The event position tags already emitted images, and the write index never
overtakes the read index. Merged paths cannot diverge again under identical
future input. Once at most four images remain, the loop tracks them in
registers, padding unused slots with copies of the first state. Reaching
unanimity fixes the entry state of the unconsumed tail. A failed probe
leaves the previously known state and remaining length unchanged.

## Scheduling and cost

Short tails run directly. Other tails enter seven size classes, starting
with lengths 16, 64, 256 and continuing by factors of four up to 65536.
Four slots draw from the largest nonempty class first. Each group advances
by the shortest remaining length in that group, then retires every finished
history and fills the vacancies. Removing finished slots in descending
index order ensures a moved slot has already advanced. Each active slot
keeps its original result index. Empty histories preserve their start
state. No padding bytes or equal history lengths are needed.

For H histories and N total events, the table inspection is allowed only
when N is at least 256 and the table has at most 4N bytes. A reset search
looks back at most 12 plus a quarter of the history length and is used
only for lengths of at least 16. For a remainder of length n at least
128, the probe depth is capped at the smaller of 1024 and floor(n/16).
Attempts grow fourfold up to that cap, so their lengths sum to at most
7/3 of the cap. Endpoint probes and the four-state loop together use at
most six transitions per attempted position. Larger live sets share a
separate budget of floor(n/4) transitions across all attempts. Initializing
their work arrays costs at most linear work in this budget.

A success guides the next depth estimate. Repeated failures suppress
probes on up to seven later histories of no greater length. These choices
affect only the amount of attempted work. Each scheduling round completes
at least one history and each remaining event executes once. Total worst
case work is O(1 + H + N).

All arrays have fixed sizes. With four-byte unsigned integers, eight-byte
pointers and 24-byte lane records, the simultaneous local arrays occupy
1,767 bytes including the probe's 256 candidate bytes and 512 tag bytes.
Scalars and call overhead are additional. There is no recursion, heap
allocation or state carried to another call.

## Applicability and limits

Examples include replaying equipment modes, bounded counters and workflow
states when only the final mode is needed. Excluding prefixes is useful
when different actions together erase earlier distinctions. Refilling
slots can keep unrelated histories advancing while a longer one continues.

Permutations never merge distinct states. A single nonmonotone row can
force the more expensive proof even when the history never uses it.
Convergence beyond the probe horizon, sparse unused reset rows and changing
behavior across histories can waste setup or leave useful cuts undiscovered.
Tiny batches can favor a simple loop. The work counts do not predict
elapsed performance.

## Checks

Compile `kernel.c` and `check.c` as separate C11 translation units and
link them together. The check compares every output with direct execution
and guards the result boundaries. It covers all 729 pairs of three-state
maps on a fixed set of histories, mixed lengths, repeated and aliased
inputs, exact-size arrays, endpoint counterexamples, reset search limits,
empty cases and maximum dimensions.
