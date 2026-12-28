# Following the next change in an integer report

The useful case is an online control with many independent rows and relatively few changes per move. `competitor(payload)` accepts the same operation, rows and positions and returns all reports in request order. Run `python3 -B check.py PATH_TO_TRIAL` with the original `trial.py` as the argument. The checker compares complete results and exact types with the three supplied methods and separate formulas.

## A competing approach

Keep one heap entry per expiring row in the direction of travel. Its key is the last integer where the current answer holds. On a jump, evaluate each expired row once at the destination. The smallest remaining expiry bounds the new reply. Save immutable replies with their validity intervals. Rewinds use binary search, and travel below the initial position starts a separate reflected sweep.

A jump can leave an uncovered gap. Compare the surrounding replies row by row, recomputing only where they differ. This works because line counts and pallet counts are monotone, and a departure record cannot reappear once passed. A rule switching from A to B and back to A would require a different gap check.

For rapidly changing sample positions, reuse the clipping decisions instead. Within a shared interval, each track is a constant or a reduced integer quotient. The method uses exact position memoization and limits interval rebuilding to once per eight new positions.

## Evidence and limits

Across the six text, shipping and departure jobs for seeds 1 and 2, the competitor evaluated 796 rows and the original endpoint directory evaluated 1,525. Each full pass counts once per row, including initial evaluation. The counts omit separate constant preparation, heap operations, searches, equality checks and tuple copying. Both sample jobs still require computing a total of 12,320 result slots on distinct positions. No elapsed speed follows from the counts.

The strongest counterexample is a report where every row changes on every tick. The checker uses 80 identical shipping rows with one unit per pallet, zero stock and 84 successive order counts. Both methods evaluate 6,720 rows. The competitor also replaces 6,640 heap entries while the original switches to a fused pass. Sparse changes can benefit from indexing, but dense changes and repeated jumps into unobserved gaps can make that work a loss.
