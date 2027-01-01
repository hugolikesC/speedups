# A shorter first call for generators, counters and periodic work

A ticket desk opens every fifteen minutes. To count openings over a stretch of time, a Python program might add one for every minute whose remainder on division by fifteen is zero. Waiting to see the same request again would be a poor way to help the first caller. The pattern is already there in the calculation. [Speedups 0.36](https://github.com/hugolikesC/speedups/releases/tag/v0.36.0) can read a function like that and use the pattern immediately.

## What the wrapper recognises

A generator sum says which terms to add. A loop with a changing quantity can hide the same information. Suppose a meter starts at seven and advances by two before the next bill. On visit i, counting from zero, the reading is seven plus twice i plus two. If the update follows the charge instead, the last two units disappear. Two meters may move at different points in the loop. The wrapper keeps those changes in order even when the range itself counts down.

A periodic condition can use two rounded counts. For a positive period m, compare the floor of a divided by m with the floor after subtracting a threshold c from a. The first count is larger exactly when the remainder is below c. For equality, look for a jump at the desired offset and check that the offset lies inside a period. This also handles negative starting values. The [guide](../../../../docs/loops.md) gives runnable examples and limits.

Each new wrapper checks that the source corresponds to the running function, including the code inside a generator. It checks arguments and built-in functions again before using an alternative. Missing source, a non-integer value, an unsuitable operation or a short range can send the call back to the supplied function. Check `loop_method` with the actual arguments before trying a range too large to finish by hand.

## What we timed

We used [24 functions with changing quantities or generators](applications) and [24 with remainders](../remainders/applications). These are deliberately suitable examples. We compared calling each ordinary function with creating its wrapper and calling it once. Separate process timings included Python startup, importing the package where needed, input, output and exit. We used CPython 3.13 and 3.15 on one Apple Silicon Mac. For each setting we took the median of three blocks per job and compared sums of those medians. The second pass changed the inputs and reversed the order.

At one million terms or 1,600 by 1,200 grid points, all 384 launch comparisons favored wrapping. The plain functions took 1.37× to 2.76× as long across the groups and settings. With imports already available the ratios reached 99.64× to 204.58×. Those larger figures leave out the time to start Python. With 200,000 positions or a 640 by 480 grid, only launches that had saved bytecode cleared our 10% target on both passes. With eight terms or a 3 by 4 grid, the original code won overall every time.

## How often did it help elsewhere?

We returned to [24 more varied examples](../broader/RESULTS.md). At 100,000 positions, three or four qualified depending on the input. The previous version had managed one or two. The plain functions took 1.10× to 1.15× as long in total in an existing interpreter. Many individual functions lost. At 64 positions none qualified. A new check that can decline a function before opening its source helped cut the average extra cost of trying from 167–185 to 54–59 microseconds.

We also reran 1,796 compatibility cases with the small-input cutoff disabled. That made it possible to check shortcuts against ordinary loops on manageable sizes. Independent exact formulas checked five very large totals without a trillion-step reference loop.

The [full results](RESULTS.md) include 6,912 launches, 7,488 calls with imports ready and a [breakdown by pattern](TABLES.md). Try a typical input and compare the result with the original before using the wrapper on a long calculation.
