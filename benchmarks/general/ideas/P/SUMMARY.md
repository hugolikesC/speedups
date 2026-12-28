# Reusing report rows across changes to one integer

A dashboard reserves 24 pixels for margins. At 350 pixels wide, it fits four 80-pixel cards. Four need 320 usable pixels and five need 400. Any width from 344 through 423 fits four. A cache keyed by exact width misses the first request at 351. The interval covers it.

## Deriving a safe interval

In `experiment.py`, every row of an ordered report depends on one editable integer. At each step, a fixed rule multiplies the row value by an integer, adds an integer bias, and divides by a positive integer, rounding down. A threshold can choose between two such rules. Only the final row values are observable. Side effects and floating-point rounding fall outside this model. Changing a rule requires a new report.

To index a row, record the path through its rules. Start with an interval containing only the final value and work backward. To undo floor division, multiply the lower bound by the divisor. Add one to the upper bound, multiply by the divisor and subtract one. Subtract the bias and undo the multiplier, rounding both ends inward. A negative multiplier reverses the bounds. A zero multiplier admits any input to that rule. Intersect the result with the inputs allowed by the observed branch.

This proves that every source value in the interval follows the same path to the same answer. Different paths can give the same answer. Their intervals can merge if no integer lies between them. Bridging a gap is unsafe. A test for zero returns false at both −1 and 1, yet true at 0.

## Paying for reuse

An edit alone triggers no row evaluation. The adaptive policy evaluates each report directly at its first two distinct inputs. If at least three quarters of its answers are unchanged, the next request at a changed input builds proofs with a forward and reverse pass over every row. Otherwise, evaluation stays direct. Reuse at a new input always needs proof.

The index intersects row intervals in groups of eight, then intersects those results. The root and an optional second, disjoint interval each certify the whole tuple. If neither covers the input, check all groups and test individual rows only in failing groups. Rerun rows with expired proofs and update the intersections. Index storage is linear in row count. A row change can require copying the entire tuple to preserve earlier answers.

## What the work counts show

Each main synthetic workload requests 64-row reports 402 times. The direct baseline skips 288 exact repeats of the last input to a report. The remaining 114 calls require 7,296 row evaluations. With 35 one-pixel width changes, the adaptive method evaluated 862 rows, including warm-up. It visited 6,034 forward stages and 2,450 reverse stages. Early cutoff stops a row when an intermediate value matches its cached value. It visited 38,955 forward stages.

Layout also required 256 pilot comparisons, 1,302 interval tests and 1,488 inputs to intersections. The policy evaluated 864 of 7,296 rows for one-unit changes to a production order and 949 for a video playhead moving one millisecond at a time. These counts depend on the inputs. The operations differ in cost.

In a three-request pallet test, the last call built the index. The policy used 1,728 divisions. Combining carton and pallet rounding took 768. Both counts exclude division by one. The index retires after two successive changes invalidate more than half the row proofs. If exactly half expire each time, the index stays active.

## Applying the idea elsewhere

Any row that can supply valid bounds can use this test. The programs in `trial.py` index interval endpoints. A short move in either direction identifies affected rows by the boundaries it crosses. The examples count lines as a text preview changes width, calculate pallets after accounting for waste and stock, and find each service's next departure as a station clock moves. In the adverse case, moving an audio playhead by a millisecond can change many sample positions.
