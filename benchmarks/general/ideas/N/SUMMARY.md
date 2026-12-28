# Proving when an integer pipeline can skip ahead

A dispatch station starts empty, receives 18 orders per tick and ships 10. Its backlog grows by eight. After 320 ticks, 2,560 orders are waiting. Charging for each closing backlog gives 410,880 order-ticks. A cache keyed by backlog and arrivals misses every time. The backlog changes every tick. One ordinary call and one probe covered those 320 ticks.

## Checking a jump

In `experiment.py`, a directed acyclic graph processes a batch of integers. Each stage reads its private state and the current outputs of its parents, then returns a new state, an output and a signed charge. The caller gets each final state and total charge, plus every requested output in tick order, including repeated columns.

Store each arithmetic progression as a run with a length, first value and step. A stage aligns its parent runs up to the earliest boundary and executes one tick. With constant inputs and unchanged state, the result repeats. Otherwise, the first state change becomes the proposed slope.

A probe runs the same rule on pairs of integers representing a starting value and a slope. Addition, subtraction and multiplication by integer constants preserve this form. For each comparison, it tracks the difference of two such lines. The jump ends before any difference changes sign, counting zero as a separate sign. A tie that breaks immediately permits one tick.

The probe must reproduce all three results at the first tick. Its next state must have the proposed slope. These checks prove by induction that each tick starts in the predicted state and follows the same branches throughout the accepted interval. Advance the state by the first change times the accepted length. Sum the charges as an arithmetic series and pass the output progression downstream. A failed slope check keeps just the ordinary tick.

The caller must supply deterministic rules with explicit state and no side effects. Use only the integer arithmetic above and comparisons for control flow. Type tests, variable indexing, division, rounding and products of changing values violate the contract.

## What the counts include

The dispatch test combines eight lines of four stations through seven summing stages. The direct loop made 79,872 calls over 39 stages and 2,048 ticks. Skipping only fixed points took 43,095 calls. With a fresh 256-entry cache per stage, 79,872 lookups led to 42,615 calls. The jump evaluator made 198 ordinary calls and 107 probes. All 2,048 outputs, 39 final states and 39 charge totals agreed.

Each batch starts cold. Batches under 48 ticks use the direct loop. For longer inputs, the evaluator samples 16 values at each end and 16 in the middle. It declines to jump if two samples each have at least four slope changes. Otherwise it scans the input, counts consumers, merges compatible runs and releases columns after their last use. In dispatch, probes created 535 pairs and used 41 divisions to locate crossings. At most 22 runs were live at once, excluding input, temporary arithmetic and returned rows.

Call counts omit the work of writing every output. Fragmentation can require a full column per live stream. Short jumps can pause probing. A fragmented early column with several uses can send the remaining stages back to ordinary execution. A constant input can still make a state alternate between zero and one. In a 32-stage test over 2,048 ticks, jumping added 122 probes to all 65,536 ordinary calls. Memoization needed 64 calls and 65,536 lookups.

## Where the structure comes from

A lighting ramp or equal line heights on a page can expose long runs between decisions. Some applications already supply the schedule. A separate method in `trial.py` uses Euclidean floor summation for rounded linear changes. It counts pixels in clipped trapezoids, totals allocated blocks across file versions and counts camera samples inside periodic light pulses. Short interrupted dimmer fades test whether setup can outweigh the work saved.
