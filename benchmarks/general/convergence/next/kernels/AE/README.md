# Proving when two trajectories determine a finite-state history

Each event selects a row mapping current states to next states. Only the final state of each history is required. A short suffix can erase all dependence on its entering state even when no single event resets the machine. Examples include counters reaching a limit, cyclic positions advanced by scaled updates, and independently overwritten status flags.

## When two states suffice

The probes start at 0 and S − 1. Agreement alone is unsafe. A row mapping three states to 0, 1, 0 leaves the middle state distinct even after many repetitions. On agreement the kernel checks for a constant row or a family shared by **every** row of the suffix. Each classification is computed on demand and expires with the call.

* **Ordered states.** A row may be nondecreasing or nonincreasing. Adjacent comparisons check the direction indicated by the endpoints. Composition preserves monotonicity up to reversal. Equal endpoint images therefore bound every other image by the same value.
* **Modular affine states.** Each adjacent difference must equal the first difference modulo S. Telescoping gives the form (m x + b) modulo S. Composition has the same form. The last probe output minus the first is congruent to −m modulo S for the composite map, so agreement forces the composite slope to vanish modulo S.
* **Independent bit assignments.** For a power-of-two state count, each output bit may be constant, a copy of one input bit, or its inverse. For each power of two h below S, the two halves of the first 2h entries must differ by the same bit mask at every corresponding position. By induction the row value is its value at zero toggled by the masks for the set input bits. Disjoint masks ensure each output bit depends on at most one input bit. Substitution preserves this property. Every nonconstant output bit differs between the probes.

For example, with six states, applying (2x + 1) modulo 6 and then (3x + 2) modulo 6 gives 5 for every input. Both rows are nonconstant. Six identity events followed by these two events make an eight-event suffix the affine check can certify.

A mixture of individually recognized rows need not preserve any common family. If the family test is inconclusive, the kernel may propagate the complete set of possible states through the suffix. Each event maps every current member and keeps one copy of each output. The compacted list never overwrites an unread member because each input adds at most one output. A singleton stays a singleton through the remaining events, so the already computed final probe state is exact. Exhausting the work allowance gives no certificate.

## Dispatch and costs

For long enough batches, a preliminary check looks for the slope-one affine case across the alphabet. Every entry must fit addition of its row's offset modulo S. The history then reduces to a sum of offsets and the initial state, with one remainder at the end. The sum is at most 65,537 × 255, which fits in 32 unsigned bits. The test is attempted only when total events reach 256 + 2AS. A single-state machine always returns zero.

Otherwise the kernel tests suffix lengths 8, 32, 128 and so on, multiplying by four up to one eighth of the history length. Attempted lengths sum to less than one sixth of a nonempty history's length. Both probes together take fewer than one third as many state updates as direct replay. Set propagation has a separate cumulative allowance of one quarter of the length in state updates. Its largest possible step number is 8,192, within the 16-bit deduplication stamps.

Unresolved histories start from their supplied states. Four independent chains advance together until at least one finishes. Completed lanes are removed in descending order and the states and positions stay indexed by history. Fewer than four remaining histories finish serially. Empty histories retain their starts. Reads use exact event and row bounds and allow aliased inputs.

For T events and H histories, work is O(AS + T + H) with fixed scratch storage. Classification takes O(S) per row inspected, including the geometric bit checks. Initializing the stamps is charged to the first S updates of an allowed set pass. The arrays total 2,340 bytes with four-byte unsigned integers and eight-byte pointers, counting even disjoint phases together. Other locals are scalars. There is no recursion or retained state.

One check uses 16 histories of length 4,096 with 45 states. Their last eight slopes alternate 5 and 3, so the product is divisible by 45. The first probes require 256 state updates in total versus 65,536 for direct replay. This count excludes row verification, event inspection and dispatch. The check reuses the same event bytes across histories and the kernel probes each independently.

Long permutations outside the rotation case, convergence beyond the probe limit and misleading endpoint collisions can incur extra work before full replay. A mostly unused alphabet can make rotation detection unattractive. The method gives no intermediate trace.

## Verification

Link `check.c` and `kernel.c` as separate C11 translation units. The deterministic checks compare against direct replay and guard the output boundaries. They include every single map on two through four states, all pairs of maps on three states surrounded by identities, a mixed-family counterexample, shared input buffers, unequal lengths, empty inputs, maximum individual and aggregate lengths, and a rotation table with one altered interior entry.
