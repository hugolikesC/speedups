# A faster way to plan an exact search

Suppose a tool searches files until one of them contains a match. There are eight plausible orders. The usual one works well enough that its users want a limit on how much more data the tool might read. At the same time they want some protection against the possibility that a different order would have found the match immediately.

The [search planner](../labs/ranked_search/weighted/GUARDED.md) solves this problem for known positive costs. It produces one fixed order and a probability distribution over orders. The fixed order respects both promises on every search. The distribution respects them in expectation for a given query chosen before the draw. Each file costs its full size, even if a match appears at the start. The model excludes opening a file and preparing the plan.

## Three places to save work

First, stop constructing the distribution if the caller only needs the fixed order. For the [338-file archive](../benchmarks/weighted-search/README.md), a complete call took 12.485 ms on Python 3.15. The [order alone](../labs/ranked_search/weighted/PLAN-315.md) took 0.312 ms. Running just the original helpers needed 0.387 ms. Most of that apparent fortyfold gain comes from asking for less output.

Second, locate the best expected guarantee more efficiently. Each file has a limit set by the favorite and another set by its earliest completion in any of the eight orders. The two limits exchange priority at a calculable ratio. The [binary solver](../labs/ranked_search/weighted/FAST.md) sorts those ratios, searches for the first feasible one and uses a final pass to recover the exact answer between breakpoints. On a constructed family of 512 jobs this reduced 513 scans to ten. The isolated time fell from 1.611 seconds to 26.65 ms. This family uses exponentially increasing costs. On the real archive both solvers needed nine scans.

Third, speed up the arithmetic that builds a distribution with exactly the requested means. This was the dominant cost on the archive. The [integer implementation](../labs/ranked_search/weighted/INTEGER_LOTTERY.md) puts target heights on a common scale. It must process a sequence of events in the right order. Comparing them as ordinary floating-point numbers could collapse two distinct events. Creating a normalized fraction at each comparison costs time.

The key is a bound on the denominator. Distinct fractions with positive denominators at most D differ by at least one divided by D squared. Their cross products differ by a nonzero integer. Multiply both fractions by a common power of two at least D squared and take the integer part. The keys now preserve strict order and exact ties. This argument is reusable whenever the denominator bound is known. The final factors, means and probabilities remain exact fractions.

## What a complete call costs

In a [new paired run](../labs/ranked_search/weighted/INTEGER-315.md) on Python 3.15, the original planner took 12.421 ms. Switching to the binary solver gave 11.393 ms. Improving the arithmetic and the feasibility checks brought the complete call to 1.620 ms. That is 7.67× faster with both requested outputs. The separate construction step fell from 9.832 to 0.899 ms. A complete call also includes checking the inputs, finding the factors and assembling the result.

Full planning on the same archive also sped up on [Python 3.10](../labs/ranked_search/weighted/INTEGER-310.md) and [Python 3.13](../labs/ranked_search/weighted/INTEGER-313.md). Across six inputs and three Python versions the observed gains over the original ranged from 4.31× to 9.23×. The tests include costs up to 180 bits. Each timed output was compared with its reference. The timers cover planning alone. Opening files and answering queries fall outside those timers. Each planner had ten timed calls per case. Reusing a plan across many searches makes the setup cost less important. If the same order always works well, choosing it directly may still be cheaper.
