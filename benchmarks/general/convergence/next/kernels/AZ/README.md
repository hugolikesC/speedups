# Certifying the last part of a finite-state history

The kernel returns one final state per event history. Each byte selects a row of a shared deterministic transition table. If a suffix takes every possible incoming state to the same final state, the entire earlier history can be skipped. A device status display, a workflow and a saturating counter can all have this property without a dedicated reset event. The method requires only the final state. It cannot reconstruct the skipped intermediate states or side effects.

## A collision is only a first test

For a history of length n at least 16, try increasingly long suffixes up to floor(n / 16). Start two walks at states 0 and S − 1. If the walks finish apart, that suffix cannot determine the answer for all possible inputs. If they meet, check the following evidence.

1. A constant row anywhere in the suffix settles the state at that event. The backward scan finds the last such row. Equal endpoints alone are insufficient, so the classifier checks that every adjacent pair agrees.
2. If every row through the first meeting is nondecreasing or nonincreasing, the two walks enclose every possible state until they meet. Either direction of monotonicity preserves this enclosure, even when it exchanges the two endpoints. A single walk then suffices for the rest.
3. Otherwise, replay the endpoints to just before the first nonmonotone row. Every integer between those endpoints becomes a candidate, including any unreachable gaps. Map this set through each remaining event and keep each distinct successor once. This preserves a superset of the true possibilities. A singleton certifies the answer. An unresolved set or an exhausted budget proves nothing, so the kernel can try a longer suffix or replay the whole history.

A row classification is computed at most once per call. The set update uses a fresh integer stamp to recognize duplicate successors. It writes in place because after processing i entries it has produced at most i distinct successors.

## A four-state example

Read each row below from state 0 through state 3.

| Event | Row |
| --- | --- |
| U | 1, 2, 3, 3 |
| G | 0, 3, 1, 3 |
| D | 3, 2, 1, 0 |
| F | 0, 0, 0, 3 |

For the suffix U G D F, the two extreme states meet at 3 after G. An input of 1 reaches 1 there. The interval after U is 1 through 3, so mapping it through G gives the set {1, 3}. D gives {0, 2} and F gives {0}. Every input therefore ends at 0. Replacing F with the identity preserves the early collision and leaves two actual final states. The check includes both cases.

## Reuse and fallback

A successful proof records a history index and a suffix length under its final event byte. The recorded suffix starts at the last reset if one was found, otherwise at the beginning of the successful probe. A later history can reuse that result only after an exact comparison of all those trailing bytes. A different starting state and different earlier events are harmless. Each slot holds one proof and all slots expire on return.

Unresolved histories restart from their actual inputs. Four independent walks advance by the smallest remaining length in their group. At least one finishes on each pass. Unfinished walks keep their positions and partial states for the next group. Fewer than four remaining walks finish individually. Short histories run directly, empty histories preserve their initial state and a one-state table always returns zero.

## Work and storage

Let L be floor(n / 16). The probe widths are L, floor(L / 4) and so on down to the first width at most eight, tried in reverse order. Their sum is at most 4L / 3. A probe of width d spends at most 2d endpoint transitions, 2d more if it reconstructs an interval, and at most d ordinary transitions after success. Set updates across all probes of one history share a separate budget of floor(n / 4) candidate transitions. Each update starts with at least two candidates because the split occurs no later than the first meeting. With at most 262,144 events, the entire call uses at most 32,768 stamps. Zero is reserved for unmarked states.

For example, if the last 256 events of a 65,536-event history all increment a state up to a ceiling of 255, a cold search with 256 states tries widths 4, 16, 64 and 256. The endpoints meet after 255 increments in the last probe. This uses 678 endpoint transitions and one final transition. Backward inspection, row classification and any suffix comparisons are additional work.

For T total events, A symbols, S states and H histories, worst-case work is O(T + AS + H). This includes lazy row checks, at most one suffix comparison per history, failed probes, worklist maintenance and full replay. Permutations never coalesce for S greater than one. Irregular rows can produce misleading collisions, and an enclosing interval can include unreachable states. A useful reset can lie just outside the probe limit. All of these can add work over a simple loop.

Across the deepest kernel call path the fixed arrays occupy 896 bytes plus 644 unsigned integers, or 3,472 bytes with four-byte unsigned integers. Scalars, pointers and compiler frame overhead are additional. There is no recursion, heap storage or persistent state. Inputs may overlap each other. The result buffer must be separate.

## Verification

Compile `kernel.c` and `check.c` as separate translation units and link them together. The check uses a direct scalar walk and guards the output boundaries. It exercises every pair of three-state transition functions on all four-event binary tails after an identity prefix, with every incoming state. Other cases cover mixed row shapes, cache collisions, overlapping inputs, unequal lengths, empty batches, maximum dimensions and the probe boundary. Both optimized C11 builds passed 746 batches containing 36,172 histories and 3,996,198 reference transitions. These checks establish agreement on the tested inputs only.
