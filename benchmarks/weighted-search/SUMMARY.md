# Cap the extra work of trying another search order

Suppose an application searches files in path order. A match might be in the first file. It might also be in a small file near the end. Can the application hedge against a bad choice without giving up too much when path order works well?

On 338 files we gave a planner eight possible orders and the byte size of every file. For every possible query we allowed at most ten percent extra bytes over path order. Within that constraint, the planner found the best worst-case guarantee relative to the cheapest of the eight orders for each query. No file contents enter the plan.

## What changed

For a query with exactly one match, path order can read 10,852.45 times as many bytes as the best supplied order. The new deterministic schedule reduces that ceiling to 20.98 times the best. In exchange, no query costs more than 1.10 times path order. A randomized plan brings the former factor down to 15.20 while keeping the latter at 1.10 in expectation. An individual random draw may overshoot the limits.

The very large first number measures a possible bad case. We also checked 32 literal queries on this repository. Path order used 23,443,775 bytes. The deterministic schedule used 22,639,562, saving 3.43%. Simply sorting by file size used 21,325,276, the lowest total among the eight supplied orders. Protecting that order instead made the total 1.43% worse. The planner optimizes for a worst case, so there is no promise of improving the average.

These figures charge the full size of every inspected file, including a file with a match. All six misses cost 2,509,154 bytes apiece under every order. Setup, operating system caches, the cost of each file open and early exit within a file can change elapsed time. This is an additive work model.

## How the guarantee works

Give each file two deadlines. One is its completion cost in the favorite order multiplied by the permitted overhead. The other is its earliest completion in any supplied order multiplied by a proposed factor. Meeting the earlier deadline for every file protects all possible single hits. Multiple matches only help because the search stops at the first one.

For one deterministic schedule we can sort by the earlier deadline. If the total size due at some point already exceeds that deadline, no order can succeed. The files due are the union of two prefixes, one from the favorite and one ranked by earliest completion. A pair of forward scans finds the exact factor after sorting.

The randomized formulation lets each completion meet its deadline on average. Every subset of files has a minimum weighted sum of completion costs. It is the same for every ordering that puts those files first. The solver finds the largest violation of these constraints and jumps to the smallest factor that fixes that violation. Repeating this step gives the optimum. It then constructs an exact draw from a mixture of at most one order per file. The weighted search game has prior literature. See the derivation for the connection.

## Checks and limitations

The original eight orders and 32 queries were frozen before finding the matches. The 10% cap is a follow-up on the same data. The table includes nine choices of cap for each of two favorite orders. A cap of exactly one forces the original order. Relaxing the cap can never worsen the optimal worst-case factor, though the actual total can rise.

Run `python3 -B guarded_report.py` in this folder to recompute the comparisons. It sums probabilities exactly and checks every file and every query against both limits. The small-instance tests also compare the solver with all permutations and an independent subset calculation. The scripted checks include fractional caps, very large integer costs, ties and discontinuities where a tiny change makes a new order feasible. The [proof](../../labs/ranked_search/weighted/GUARDED.md) gives the scan bounds. The [table](GUARDED.md) shows the complete trade-off on these files.
