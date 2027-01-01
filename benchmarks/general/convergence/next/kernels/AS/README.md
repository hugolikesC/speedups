# Searching event histories for the next state change

A finite-state processor may ignore most event types while it waits for one of a few signals. An editor waiting for a closing delimiter and a package tracker waiting for a transfer can both have this property. Even a signal that changes some states may leave the current one untouched. This implementation indexes the events that can change **each state** and searches directly for the next such event.

The inputs are a table of byte-valued state transitions and independent histories. A table row is indexed by the event byte, then by the incoming state. The only output for a history is its final state. The method cannot skip events if intermediate states or event side effects are observable.

## Example

| Event | From 0 | From 1 | From 2 |
| --- | ---: | ---: | ---: |
| 0 | 0 | 1 | 2 |
| 1 | 1 | 1 | 2 |
| 2 | 0 | 2 | 2 |
| 3 | 0 | 0 | 0 |

Start at 2 and process `2 3 2 0 1 1 2 0`. Event 3 resets every possible incoming state to 0. After it, only event 1 can change state 0. The first 1 moves to 1, where the second 1 has no effect. The next 2 moves to 2, which is stable for the rest of the reset-free tail. The final answer is 2. The example illustrates the reasoning. A job this small takes the direct loop.

## Correctness

1. **Remove the prefix through the last reset.** A row is constant precisely when its first S−1 bytes equal its last S−1 bytes. The endpoint check can reject a row early. The last constant event makes its entire prefix irrelevant. With a single reset code, a reverse walk can discard 256-byte blocks in which a byte search proved the code absent. The remaining reverse scan finds the last reset or exhausts the history. Only after this proof may the exit lists omit reset codes.
2. **Determine the complete exit set on demand.** For a state x, inspect the table column at x. Record each remaining code whose output differs from x. A fifth code marks the column as dense. No partial list is ever used for skipping. An empty list proves the current state is final. Each descriptor remains valid because the table is immutable and all the tails in this call exclude resets.
3. **Search for the first exit.** In a block, start with the full block length as the end of the search. After each code, the retained position is the earliest occurrence among the codes tested, or the block length. A later code can improve that position only in the preceding bytes. If no code occurs, every event fixes x. Otherwise apply the transition at the earliest position and repeat from its successor with the new state's own list. This consumes disjoint prefixes in order.
4. **Certify convergence when possible.** A remaining suffix map F sends each possible incoming state to the state after that suffix. It starts as the last event row. Prepending row R gives the map x ↦ F(R(x)). Two alternating buffers keep input and output separate. A constant map proves the answer for every prefix. Failure to prove constancy discards the temporary maps without consuming any events.
5. **Finish unresolved histories.** Up to four independent streams advance together through a common length. Each retains its own cursor, state and output index. Completed streams write their final state. In-place compaction copies surviving streams only into already processed slots. The last few histories use a direct loop. Empty histories return their starts, and a one-state table has only output zero.

## Work and limits

Let N be total history length and H the number of histories. The reset classification and all lazy column discoveries together cost O(A S) table work per call. Constant-row checks can stop early, as can discovery of a fifth exit. The reset scans cost at most linear work in N.

For a single exit the search uses `memchr` on chunks of up to 16,384 bytes. For two to four exits the initial window is 64 bytes. It doubles after misses up to the same cap. In that case the last window is bounded by the sum of completed windows plus 64. At most four searches examine a window. Two gaps shorter than twelve bytes per exit code end this strategy for that history. With ordinary linear first-occurrence searches, total search work is O(N + H).

Tails with at least 32 × S events and more than two states get a convergence attempt if exit searching leaves them unresolved. For n remaining events, the algorithm constructs at most floor(n / 8) map entries, each requiring one row read and one dependent suffix lookup. Checking the maps for equality of their entries costs at most linear work in the constructed entries. The unresolved loops consume at most N transitions. The overall bound is O(A S + N + H).

For example, let S be 2, A be 256, code 255 swap the two states, and all other codes be identities. Four histories of 65,536 zeros with both start states represented need 256 row endpoint checks, two 256-entry column scans and 16 single-code searches. There are no event-driven state transitions after discovery. The searches still inspect 262,144 bytes. A direct loop makes 262,144 dependent transition lookups. These counts do not compare elapsed costs.

A batch with fewer than 256 events or fewer than four events per alphabet entry uses a direct loop. Tails under 64 events bypass exit discovery. These cutoffs, the exit limit and the search budgets are heuristics. Frequent exits, many distinct active codes, rare resets and nonconverging permutations can add setup and searches without avoiding much work.

The largest fixed arrays are 128 job records, 1,280 bytes of exit descriptors, 256 reset flags and two 256-byte maps. With 24-byte job records these occupy 5,120 bytes including the nested convergence call, plus scalar locals and call overhead. There is no heap allocation or state retained across calls. Each search is limited to unconsumed bytes. Row comparisons stop at the last valid state. Byte accesses require no additional alignment or padding. Input aliases are safe because only the separate result buffer is written.

## Checks

Compile `kernel.c` and `check.c` together as C11. The deterministic checker compares every output byte with a serial evaluator and checks surrounding output guards. It includes all 729 three-state binary transition tables, changing exit lists, delayed and missing resets, near-constant rows, converging and nonconverging suffixes, aliased inputs, empty jobs, unequal lengths and maximum-size histories.
