# Can the previous report survive an edit?

The useful general rule is to maintain the cheapest evidence that an answer is still valid. The main limit is the cost of failed checks. A change to one input can force a new report almost everywhere, after the program has already paid for validation. Repeated writes can also trigger work that cancels before the batch ends.

`competitor(payload)` builds all state from the current input and returns every committed report in order. Its strongest alternative is an **exact linear-time solver for the travel ring**. This uses the three allowed offsets and nonnegative costs. It requires no priority queue.

## Why the ring solver works

First compute the best backward-only costs using steps of −1 and −3 that stay at or above zero. Compare them with the costs of taking only +1 steps around to zero. Every label now represents a real route. The forward-only costs decrease toward the end of the array, so taking the smaller label preserves all backward inequalities except possibly the two wrapping express edges. A forward edge can improve a label only where the backward-only costs drop. If these exceptions pass, every edge satisfies the shortest-path inequality and the answer is exact.

Otherwise use at most three ascending correction sweeps. A simple shortest route exists even with zero costs. A −1 edge immediately following a +1 step would revisit a stop. A −3 edge can follow at most two consecutive +1 steps for the same reason. Longer forward runs must finish at zero and are already covered. Combining each short run with the backward edge leaves a decreasing index except for express edges from stops 1 and 2. A simple route uses each at most once. Successive sweeps therefore cover routes with zero, one and two such wraps.

Both supplied travel histories required two solves apiece and no correction sweeps. The ten-stop counterexample in `check.py` needs all three. After two sweeps stop 1 still has label 9. The third finds its zero-cost route. A changed nondepot row with a zero cost conservatively triggers a fresh solve because a tight zero-cost cycle can lose its exit.

## Other tradeoffs

* The profile solver keeps record highs approaching the maximum from either side. A skipped point lies below or on a chord to the maximum. Lowering a vertex can expose an entire span between surviving supports. Monotone heights can defeat the initial filter.
* A line stores its unused space. Moving a boundary transfers the signed width of the crossing words to the next line. Reflow can still reach the final word.
* Sparse priority edits locate the old and new positions by binary search on unique priority and index keys. Moving a list entry can shift many pointers. Larger batches sort the current permutation once.

Run `python3 -B check.py path/to/trial.py`. The checks compare complete histories, exact nested types, online prefixes and retained replies with independent references. These are correctness and work observations. They establish no elapsed-time advantage.
