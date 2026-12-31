# When 200,000 updates cost less than a millisecond

A machine lays square tiles in rows. Each pass exchanges the two ends, shifts the next starting point, moves up a row and adds to a running travel total. The [mosaic example](new/BT/README.md) asks where the machine ends up and how far it has moved. For 200,000 rows, the straightforward loop took 20.675 and 20.236 milliseconds. The selected general method took 6.291 and 5.500 microseconds. This was the best of 24 reserved examples in both passes.

The broader result also held. Across those 24 jobs the literal loops took 477.499 and 396.936 milliseconds in total. The accelerated calls took 0.577 and 0.489 milliseconds, giving ratios of 827.08× and 812.15×. Every one of those direct loops lost. At twelve steps, every one of the same loops won. For a handful of rows, keeping track of possible shortcuts can cost more than simply doing the work.

## What makes a jump exact

The [input](README.md) describes a short schedule that repeats. Each new number is a sum of old numbers multiplied by specified integer coefficients, plus a constant. All fields in a step read the same previous state. These are affine updates. Combining a complete period of them gives another affine update. The tile machine returns to the same horizontal endpoints after a period while height and travel keep increasing.

Take the difference between two states at equal phases of the schedule. After one more period, the same constant is added to both, so it cancels in their difference. That leaves a fixed linear transformation of the difference. When a whole vector of successive changes repeats, its future follows the same sequence. The algorithm can multiply the net displacement by the number of complete repetitions and account for any leftover steps.

Another exact test applies to differences of differences. If a whole difference vector becomes zero, it stays zero under the linear transformation. Binomial coefficients then give the later state without simulating the intervening periods. When those tests fail, the algorithm can square the period transformation and apply powers according to the requested step count. The underlying mathematics is standard. The practical question was how much of that machinery the first call needs.

## What the measurements cover

We ran 24 general implementations on 24 familiar applications and [fixed two finalists](CHOICES.md) after 6,912 development calls. The next comparison included 24 more applications with new structures, plus new seeds for the familiar ones. The same starting state and schedule were used at all four horizons for each job. All 11,424 calls agreed on every integer in the final state.

Each time is the median of seven calls with the inputs already in memory. Building transformations is inside the clock. Imports, input preparation and the [public interface’s checks](../../../docs/periodic.md) are outside it. The two passes used CPython 3.13.18 and 3.15.3 with reversed order on one Apple Silicon Mac. At 4,096 steps, the direct comparison gave 18.79× and 17.48×. At a quadrillion steps we measured only the fast methods. The selected method averaged 28.81 and 26.67 microseconds across the reserved jobs.

## Choosing a baseline

At 200,000 steps the dense matrix reference took 22.51× and 30.22× the selected method’s total time. Against the second finalist the gains were just 1.43× and 1.61×. The handwritten specialists for familiar applications were faster still. Those results answer different questions. [Individual timings](RESULTS.md) show where a more specific implementation wins.

Use this technique if the rules are fixed and the final state is all you need. It cannot skip a required history of outputs. Rounding, conditional resets or a rule that changes in response to an event can invalidate the calculation. Exact integers can also grow too large to represent at a useful cost. The public method checks computed powers and rejects results beyond its size budget.
