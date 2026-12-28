# Can the first answer arrive sooner?

A catalog import arrives with 65,536 product labels. Only 128 different labels appear. For each position a Python function normalizes Unicode, folds case and cleans up whitespace. The same expensive calculation comes up over and over. This is an opportunity to save time even if this batch is the only one the program will ever handle.

The [one-batch path](../../../docs/first.md) inspects a prefix without running the function. If sufficiently many inputs repeat, it checks that all values have the same supported plain type. It computes a table on demand, gathers answers in order and discards its state. At most 4,096 answers at a time are indexed by input. A short batch or a prefix with few duplicates takes the direct route. Every decision happens inside the call. No training inputs, installed native code or saved profiles are needed.

## Two clocks for the same result

We started a new Python process for each method on each batch. The first clock ran from before launch to a signal sent when the answer was complete in memory. It includes interpreter startup, imports, reading and decoding the input, setting up the method, executing it and signaling the parent. The second clock inside the child measured just the first call after imports and input reading. The child waited for a reply before checking the output. We checked all positions and types outside both clocks. Neither measurement includes writing a finished catalog to disk.

We ran the ordinary loop twice in separate processes to see how much otherwise identical runs could differ. One is the fixed comparator. The other gives a sense of noise. A fourth process trained the earlier planner on two separate examples and applied the selected method. It paid for reading both training examples and for tuning.

## The clearest win

For the large repeated label batch, the first answer from package sources arrived in 60.05 ms on Python 3.13.18 and 57.59 ms on Python 3.15.3. Direct Python took 87.21 and 81.57 ms. The new path beat the fixed direct call on every one of the eight paired runs on each build. The earlier workflow with calibration took 538.35 and 531.66 ms. All of these figures are medians. With package bytecode already prepared the one-batch times fell to 55.24 and 52.68 ms.

Inside those same source runs, the first call alone took 4.29 and 4.21 ms. The corresponding direct calls took 32.72 and 33.17 ms. That is a 7.62× and 7.88× advantage on the work itself. A user waiting for Python to start saw a smaller 1.45× and 1.42× advantage. Both are valid answers to different questions.

For a new job with 1,024 repeated labels, the first call saved about 0.39 ms on both builds. From process launch, it won on Python 3.13 and lost on Python 3.15. Startup variation can erase a small gain.

## Where it lost

On the 16,384-item repeated integer case the function merely adds one. The direct calls after imports took 521 and 558 microseconds. With the new adapter the figures rose to 702 and 731 microseconds. Hashing, checking and gathering cost more than doing the arithmetic. The adapter lost all eight paired calls on both builds for that case.

Across the thirteen source cases the new path beat the direct process median in just four cases per build. Even the sign of a small difference can change between runs. Adding up one median per case gave ratios of 1.015× and 1.032× against direct, and 2.72× and 2.85× against training the previous planner from scratch. The large repeated job accounts for much of the saving. A different traffic mix can reverse it.

The [test plan](PLAN.md) fixed all cases and the order rules before measurement. The [full tables](RESULTS.md) give both clocks, direct control gaps and every loss. The two Python versions shared one arm64 Mac. The tests used synthetic data and a potentially warm filesystem. Replaying all 1,664 children verifies answers and selection decisions. Reproduction of the timings requires a fresh measurement.
