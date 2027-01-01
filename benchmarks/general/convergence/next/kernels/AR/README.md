# Certifying a history suffix with four probes and a shrinking state set

A finite transition table processes event histories with different initial states. Only the final state of each history is observable. A suffix that sends every possible state to one value makes the preceding events irrelevant. This can happen even when every individual event preserves some distinction.

For example, on states 0 through 4 let F halve its input with rounding down and let G add one modulo five. In the suffix F F F G the possible states after the first F are 0, 1 and 2. After two they are 0 and 1. After three only 0 remains. The final answer is 1 for any earlier history. The same reasoning applies to event reducers for a display controller or to a workflow status reconstructed from a log. It requires deterministic transitions, a fixed table during the call and no intermediate outputs or side effects.

## Choosing work

The kernel handles a singleton state space immediately. If the batch has at least 16 times as many events as table entries, it checks whether every row is a permutation. A row with no repeated image is a bijection on this finite set. Composing bijections preserves distinctions, so a successful check rules out all constant suffixes for more than one state.

Histories shorter than eight events run directly. Otherwise the kernel can reuse an exact match to the most recently certified suffix. It also recognizes adjacent identical histories with equal starts and resolves those copies in increasing order once their predecessors are available.

For histories of at least 32 events the kernel can inspect the final eighth backwards for a constant row. It samples three positions to reject varying rows cheaply. Equality of the entire row with itself shifted by one over the shared length proves that every adjacent pair is equal. The kernel records each encountered symbol's classification for the call. A constant row fixes the state right after that event. Processing can resume there. When every symbol is known to vary the scan is unnecessary.

Let n be the length still to process. The kernel tries suffix lengths 4, 16, 64 and so on through n / 16. Each trial requires at least S remaining units from a shared allowance of floor(n / 4) state transitions for tracking sets, where S is the number of states. The thresholds limit speculative work. They are heuristic choices and cannot predict a machine's actual break-even point.

## Why a certificate is exact

1. Run the suffix on four seeds spread over the state space. Different final states disprove constancy. For S at most four, the seeds cover all states. For larger S agreement only permits a more thorough check.
2. Begin with all S states. Map the current set through one event and keep the distinct images. A step number on each image suppresses duplicates for just that step. The output list can overwrite the input list because processing one entry appends at most one entry. By induction the list contains exactly the states still possible after that prefix.
3. If one state remains, the rest is deterministic. The original probes already carried that state to the answer, so no further scan is needed. For two to four remaining states the kernel fills four lanes with those states, repeating entries as needed, and runs the rest of the suffix. Only full agreement succeeds.
4. Exhausting the allowance or finishing with multiple possible outputs leaves the original computation intact. An accepted suffix is reusable for a different start or history length because the proof quantified over every entering state. Reuse requires equality of every suffix byte.

Unresolved histories run in four independent lanes through the shortest remaining lane length. The kernel writes completed results by original position and replaces finished lanes from the end of the work list, processing removals in descending lane order. Moved jobs have either already advanced for this round or were waiting outside it. The final one to three jobs finish serially. Empty histories preserve their starts.

## Work, space and limits

For T input events, H histories and A symbols, worst-case work is O(T + H + AS). The optional permutation test examines at most T / 16 entries. Lazy row classification compares at most S bytes per encountered symbol. The two equality checks per history compare at most twice its length in total. All trial lengths for a history sum to less than n / 12. Each trial runs at most two four-lane passes over its length, in addition to the budgeted set transitions. Together these account for less than 11n / 12 transition lookups for positive n before possible ordinary replay. Initializing the step marks costs O(S) per set check and each such check pays S from the allowance. Trial lengths never exceed 4096, so a 16-bit tag is sufficient.

In the constant-prefix check, eight 512-event histories share a four-event ending. The first two of those events reduce 32 states to eight and then one. This requires 16 probe transitions and 40 set transitions. The seven later histories need only suffix equality for reuse. This count excludes table inspection, reset detection, history dispatch and writing results.

Fixed local arrays peak at 128 job records plus 1152 bytes, including the larger of the verification workspaces. With 16-byte job records this is 3200 bytes plus scalar variables and call overhead. There is no recursion, heap allocation or retained state. Inputs need no extra accessible bytes. The kernel writes only the specified output positions.

Long-lived distinctions outside the four probes can consume the verification budget without any shortcut. Rare resets outside the search window and convergence deeper than the largest trial can be missed. A table containing unused noninvertible rows can defeat the permutation check. Short, unequal histories can also leave little independent work for the lanes.

## Verification

Compile `kernel.c` and `check.c` as separate translation units with a C11 compiler and run the resulting check program. It compares every output to serial replay and checks input preservation and guard bytes. Cases include all 729 binary-alphabet tables on three states, all four-symbol endings for those tables, deceptive probe agreement, long contractions, unequal lengths, shared input storage, exact buffer ends, empty histories and the maximum total event count.
