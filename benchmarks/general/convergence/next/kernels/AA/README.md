# Prove suffix convergence before replaying event histories

The input is a batch of finite-state histories sharing a transition table. A byte selects a row, and the current state selects a byte within that row. Only the final state of each history is observable. For example, a display controller might recover its mode from recorded changes, or a workflow viewer might reconstruct the final status of each item. Earlier events can be discarded when a suffix has the same outcome from every entering state.

## Bounded trials

Lengths below 16 run directly. Lengths from 16 through 63 enter the replay queue. For a history of length n at least 64, try the final four events and then progressively longer suffixes. The maximum depth L is n divided by 32, rounded down and clamped to 4 through 1024. Each trial quadruples the depth unless that would exceed half the limit, in which case the next trial uses L.

Start two trajectories at states 0 and S−1. Save the first trajectory after each step. Different final states rule out universal convergence for this suffix. If the endpoints agree at state x, one of the following proofs is required.

* For two states these trajectories cover the whole domain. A one-state table is handled before any trials.
* A constant row anywhere in the suffix puts every trajectory in the same state. Comparing a row with itself displaced by one byte checks equality of all adjacent entries.
* If every row is nondecreasing or nonincreasing, the two endpoint trajectories bound all trajectories. A decreasing row exchanges the bounds. Equal final bounds leave only x. Row classifications are computed on demand and shared within the call.
* Otherwise follow each interior starting state until it meets the saved path at the same step. While looking for a meeting, overwrite only the entries already compared. On a meeting, the newly written prefix and the unchanged tail form another valid path to x. Every previously proved trajectory still ends at x. A miss or an exhausted budget discards the trial. The next trial constructs a fresh path.

For example, consider four states and rows `a = (0, 2, 0, 2)` and `b = (3, 1, 3, 2)`. Neither row is constant or monotone. The suffix `a b a b` sends every state to 3 because a selects 0 or 2 and b sends both to 3. The endpoint trials need eight transitions and the two interior starts each meet the current path after two steps. In contrast, the row `(0, 1, 2, 0)` preserves two distinct interior states even though the endpoints agree.

## Replay of unresolved histories

Every unresolved history enters replay with its actual initial state and position zero. If the queued volume V justifies construction, compose all ordered event pairs. Entry `(a, b, s)` stores `table[b][table[a][s]]`. The kernel builds this table only if its size C = S times A squared is at most 16384 bytes and V is at least 8C. This decision excludes work already retired by the trials.

Four independent histories advance together up to the shortest remaining length. Each pair lookup consumes two events in order. An unmatched final event uses the original table. The same loop can use only single events when pair construction is disabled. An unfinished history returns to the queue with its exact state and consumed length, so an odd chunk boundary needs no alignment or padding. Two-way and single-history loops finish the smaller queues. Each chunk finishes at least one history. All saved states use the original output indices. Empty histories keep their starts.

## Work, space and limits

The sum of trial depths is at most 2L. The two endpoints therefore require at most 4L transitions. The interior trajectories share a separate budget of floor(n/4) transitions across all trials. Since L is at most n/16, the trial transitions cost at most n/2 before possible replay. Classification adds at most one row scan per symbol per call. Pair construction uses two transition reads and one store per entry. Total work is bounded by a constant times the number of events plus S times A, the history count and the fixed initialization.

The kernel's fixed local arrays total 17792 bytes plus 128 unsigned integers, or 18304 bytes with four-byte unsigned integers, including the probe path. Other locals are a fixed number of scalars and pointers. There is no allocation, recursion or state between calls.

A convergent suffix can eliminate a long prefix. For other histories a pair lookup can shorten the dependent state chain. Neither guarantees lower running cost. Permutation tables reject every convergence trial, a distant reset can lie outside the trial limit, and a wide alphabet can rule out pair construction. Row classification, pair setup, cache pressure and queue handling can outweigh savings even on valid batches.

## Verification

Link `check.c` and `kernel.c` as separate C11 translation units. The deterministic reference processes every event in order and checks each output and its surrounding guard bytes. The tests enumerate every pair of two-state and three-state functions with every four-event binary suffix after an identity prefix. Other cases include false endpoint agreement, mixed monotone directions, nonmonotone convergence, empty and uneven histories, overlapping input buffers, exact pair construction cutoffs and maximum dimensions.
