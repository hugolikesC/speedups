# Reusing cached prefix results when an edit stops propagating

Consider a queue of jobs on one machine. An edit moves the first job’s finish from time 5 to time 7. The next job cannot start until time 10 and takes 3 units, so it still finishes at 13. A reader asking about the first job must see the change. A reader asking about the whole queue can reuse the remaining schedule if no other jobs changed.

This pattern arises whenever a program processes a sequence from left to right and clients ask for the state after different numbers of items. Computing the state after the first k items is a prefix fold. Reads and replacements follow arrival order. A read of length zero returns the initial state.

## How to reuse a suffix

A simple prefix cache saves the state after each item it visits. It discards the suffix starting at each edit. The next read rebuilds as much of the missing prefix as it needs. Keeping the old states available lets the program detect when the effects of an edit have ended.

Use a bit mask to mark edited positions in the cached interval. Multiple writes to one position share a mark until a read reaches it. Start with the earliest mark inside the requested prefix. Apply the transition to the current item and the preceding state. If the result changes, store it and mark the next cached transition. If it matches, jump to the next independent mark. A short read can leave work pending for a longer one.

Each unmarked cached transition maps its stored input state to its stored output state. Processing marks in order makes the predecessor correct before each repair. This guarantees the same ordered replies as recomputing every requested prefix, including replies between edits.

The sequence has fixed positions. Items and states must be immutable, and the transition must be deterministic, defined for all valid inputs, and free of observable side effects. Equal states must agree on every observable detail and every future transition. For text layout, comparing line numbers alone is unsafe because the column determines whether the next word fits.

## Costs and observations

For N items, the cache copies N references and initializes N + 1 state slots. The first read computes its entire prefix. Storage is linear in N plus the saved replies for bounded states. Repair visits each affected position at most once per read and never calls the transition more often than the simple prefix cache. It also pays for equality tests and mask operations, which can span multiple machine words.

The demonstration in `experiment.py` counts edit marks, bit probes, repairs, successor marks, and budget tests. The guard credits each step skipped between a match and the next mark or the end of the requested cached prefix. If the maintenance count exceeds 32 plus four times this credit, it switches permanently to simple prefix caching. This rule is a heuristic.

Each of four synthetic traces has 64 items, 72 edits, and 385 replies. Starting over took 13,864 transition calls per trace. The simple prefix cache used 1,324. Guarded repair used 232 for job completion times, 400 for layered style flags, 1,204 for word wrapping, and 1,324 for running sums. Increasing a summand changed every later total. In the job trace, the guard also counted 840 maintenance operations. These work counts depend on the input.

The guard can give up too soon. On the same wrapping trace, repair without the guard used 646 calls. Even a single short read pays for the full state array, so cheap transitions and infrequent reads can favor direct evaluation.

## Further applications

The programs in `trial.py` track printing and binding completion times, update cursor positions after word widths change, and recompute a pixel after edits to translucent brush strokes. Idle periods, line breaks, and integer rounding can each bring two computations back to the same state. An overloaded print shop tests the opposite case, where an early delay can persist through the entire queue.
