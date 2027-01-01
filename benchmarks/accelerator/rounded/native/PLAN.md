# Select an integer calculation for a native command

The command needs a general solver for a [rounded cubic total](../README.md). Compare 24 independent Go implementations of the same typed function using the [previous workloads](../PLAN.md). Each receives four bounded, signed 64-bit integers and ten bounded weights by value. It must return an exact, independent arbitrary-precision integer. A later invocation must leave the previous answer intact.

## Decision rule

First require exact agreement on 4,224 arithmetic cases and 216 additional inputs covering the timed jobs and the 24 source-form applications at three lengths. Use the independent interpolation results. Failures must be fixed and rechecked before timing.

Select the smallest sum of job medians on the 72 initial problems of pass one, breaking ties by the published order. Check how well the same choice does on the 72 transfer inputs in both passes, including individual lengths. Treat a total within 10% of the fastest candidate on transfer in each pass as competitive within this set. Report every candidate and both passes. Compare with the median candidate as a descriptive reference. The Python methods and a native command have different input and launch costs.

Use eleven randomized blocks per input in a single Go process with one scheduler processor. Each observation covers one complete calculation on supplied numbers. Reverse the order of jobs and methods for pass two. Check answers after each timed calculation. Record heap allocations separately using Go's allocation counter with one preparatory call and 12 measurements. Allocation counts exclude bytes and may depend on the toolchain. This study excludes decoding, input validation, reading a file, process launch and formatting.

The applications and exact answers are already known. This is a choice between implementations on a development set. No independent application holdout or launch-speed claim is made.
