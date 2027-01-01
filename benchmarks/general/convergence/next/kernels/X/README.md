# Choosing a suffix proof for a batch of finite-state histories

Only the final state of each history is observable. A segment that sends every possible incoming state to the same state makes its entire prefix irrelevant. The kernel uses one history to decide how far from the end to look for such a segment. It checks the proof separately for every history it shortens. Remaining work runs in up to four independent lanes.

## Example

Take four states numbered 0 through 3 and three transition rows.

| Event | From 0 | From 1 | From 2 | From 3 |
| --- | ---: | ---: | ---: | ---: |
| A | 0 | 1 | 1 | 1 |
| B | 0 | 0 | 2 | 3 |
| C | 3 | 2 | 1 | 0 |

A followed by B sends all four states to 0. Each row by itself has multiple outputs. For a single 128-event history whose last 16 events are A, B, thirteen copies of A and then C, the kernel tries that 16-event suffix. The two extreme states meet after B. The remaining fourteen transitions end at 3. This uses four transition lookups for the proof and fourteen for replay, plus the separate table classification.

## Batch policy

Write N for the total event count. Empty histories immediately return their start. With one state all results are zero. For N at least 128 and at least the integer part of A times S divided by two, inspect the table once.

* Comparing each row with itself shifted by one identifies rows whose adjacent entries are all equal. If any exist, search the last eighth of each history backwards for the last such event. Its output is fixed, so begin there with that value and keep only later events.
* If every row permutes the two extreme states among themselves, they stay distinct forever. No segment can erase the entire starting state. Skip the proof phase.
* If each row is nondecreasing or nonincreasing, in either direction independently, its composition with any other such row is monotone in one direction. The resulting image lies between the two endpoint images. Agreement of the endpoints proves agreement everywhere. Two-state rows always have this property.

Unless the extreme states rule out convergence, try the last eighth of the longest remaining history if it has at least 96 events. Start with the full set of states, or just the endpoints under the ordering condition. A successful proof commits the shorter history. The first meeting depth d sets the batch search window to three times d, capped at one eighth of each remaining length. Try this once on every remaining history of at least 32 events, including the shortened pilot if eligible. A failed pilot sends the batch straight to replay.

The factor of three allows for variation in the point at which paths meet. The cutoffs are heuristics. A miss never changes the job.

## Correctness on unordered tables

Inductively the live list contains exactly the image of all states through the segment so far. Apply the next row to each member and retain each distinct output once. The step number marks seen outputs, starting at one. It cannot exceed 8,192 because the longest window is one eighth of 65,536. In-place compaction writes at or behind the current read position. With two states left, two scalar transitions per event suffice. One remaining state certifies the cut. In particular, endpoint agreement alone would be unsafe for a row such as `(0, 1, 0)`.

Each successful cut preserves the final state for any actual incoming path. Applying a second cut is therefore safe. Each replay lane consumes exactly its own next event and state. A group advances only as far as the shortest remaining length, then removes completed jobs in reverse lane order. A replacement is an untouched job or a lane already advanced in this round. Each result goes to its original slot. This also handles repeated and overlapping input buffers.

## Work and storage

A proof on n remaining events has a budget of floor(n / 4) transition lookups. Four consecutive initial steps preserving the complete unordered state set also stop that attempt. On failure, proof plus replay uses at most 5n / 4 lookups. On success, at most n / 8 events remain, so even a further failed proof fits the same bound. The backward search inspects at most N / 8 event bytes and reads one fixed output per reset cut. Classification costs O(A times S) only when A times S is at most 2N + 1. There are at most H + 1 proof attempts, each with up to 256 marks to clear. Replay needs at most H completion rounds.

Fixed automatic arrays occupy `128 * sizeof(Job) + 512 + 256 * sizeof(uint_least16_t)` bytes in total. With 24-byte jobs and two-byte marks that is 4,096 bytes plus scalar locals and call frames. There is no allocation, recursion or retained state.

Saturating counters and event-driven modes that forget earlier choices can admit short proofs. Unrelated histories may have very different meeting depths. A single pilot can miss a useful window or cause fruitless verification. Permutations, rare resets outside the window and long stretches of distinct states can leave the full replay cost plus setup. Short batches may favor a simple loop. The work bounds give no elapsed-time prediction.

## Checks

Link `check.c` with `kernel.c` as separate C11 translation units. The scalar comparison checks output guards, empty and maximum lengths, all pairs of three-state maps on selected histories, overlapping inputs, mixed monotone directions, false endpoint agreement, long image-set traces and unequal lane lengths.
