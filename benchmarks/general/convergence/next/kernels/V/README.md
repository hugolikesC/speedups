# Interleaving histories by the work left after suffix checks

A finite event table gives one transition for every event and current
state. A batch can contain independent histories of very different lengths.
The kernel first checks whether the end of each long history determines
its answer. It then schedules the remaining work by length. Only the final
state of each history is observable.

## When earlier events can be discarded

For a history of length n at least 128, inspect the last
min(256, floor(n / 32)) events backwards. Classify each encountered
transition row once per call, sharing the classification across histories.

* A constant row fixes the state regardless of earlier events. Resume
  immediately after its last occurrence with that value.
* Otherwise, if an inspected row has at most four distinct outputs, choose
  the earliest such row in the window. Its complete image contains the
  actual state after the row. Apply all later events to those image values
  in parallel, duplicating one value to fill unused lanes. If the final
  candidates agree, their common state is the required result.
* If neither case applies, use the longest suffix of inspected rows that
  are each nondecreasing or nonincreasing in the state index. A row with
  more than four outputs must pass a full order check to qualify. The
  composition of these maps is monotone even when the direction changes.
  Thus the images of states 0 and S minus one bound the image of every
  possible entering state. Equal endpoint results prove a unique answer.

When the check is inconclusive, replay the entire history from its input
state. No prefix is discarded on the strength of a sample of states.

For example, take six states and two rows in state order,

    F = (1, 4, 1, 4, 4, 1)
    G = (2, 3, 0, 5, 3, 4)

A long history ending with two identity events followed by F and G ends
in state 3. F can only produce 1 or 4, and G maps both to 3. Neither row
is constant. Comparing just the two endpoints of F would be unsound,
since those agree at 1 while several other inputs produce 4.

## Scheduling the residual paths

Single histories and remainders shorter than eight events use a scalar
loop. Bucket other remainders by powers of two, largest first. The first
eight pending histories, or all of them if fewer remain, form the active
group. The inner loop takes one event from each lane per iteration. Only
successive events within a lane depend on each other. Fixed group widths
give a compiler the opportunity to unroll the lane loop.

A group runs for the smallest remaining length in it. This prevents
overreading and finishes at least one history. Each cursor, remaining
length and state belongs to the original history index. The invariant
is that this state equals the result of its already consumed prefix,
and the cursor names the next event or the end of that history.

When a lane finishes, move the first active index into its queue slot and
advance the queue front. Process lane positions from left to right. At
each removal the front is at or before the current position, so this
move cannot disturb an unprocessed lane. The next group keeps exactly the
unfinished histories and fills vacancies from the queue. Results remain
in input order. Empty histories preserve their supplied starts.

## Cost and limits

Let N count events, H histories, A letters, S states and D distinct
letters classified. Window scans examine at most N / 32 event positions.
The extra candidate walks take at most N / 8 transition lookups in total,
excluding classification. Remaining paths execute at most N transitions.
Classification takes O(SD) work, and D is at most A. There are at most H
group rounds, each handling at most eight lanes. Initialization and
scheduling take O(A + H) work under the specified length bound.

The kernel's fixed arrays contain 1288 bytes, 398 unsigned integers and
136 pointers. That is 3968 bytes on a system with four-byte unsigned
integers and eight-byte pointers, plus scalar locals and call frames.
No per-event storage, recursion or state across calls is needed.

This approach can apply to independent workflow traces, device modes or
categorical simulations. It requires exact deterministic transitions and
no observable intermediate actions. It can miss a synchronizing sequence
outside the window, or inside it when general rows merge states without
a usable image or order proof. Permutations can pay the check cost with
no reduction. Classifying many large rows on short histories, frequent
lane changes and one dominant history can also favor simpler loops.

## Validation

Compile `kernel.c` and `check.c` together as C11. The checker compares
against scalar replay and checks the output boundaries. It exercises
every pair of transition rows on three states with every four-event
binary tail and every start. Other cases cover all eight-lane completion
patterns, a nonmonotone endpoint trap, constant and ordered rows, sparse
images, empty histories, maximum sizes, uneven lengths, overlapping
inputs and repeated calls after changing the table.
