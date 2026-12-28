# A descending queue can hide quadratic work in rejected jobs

The batch solver returned the same complete answers as direct evaluation and an independent reference in all 2,958 tested batches. Its admission loop can still approach the work of a fresh scan for every budget. Counting only the jobs it appends misses this cost.

## Why the shortcut stalls

Consider the costs 12, 10, 8, 6, 4, 2, 1. In descending budget order, 11 admits indices (1, 6), 9 admits (2, 6) and 7 admits (3, 6). Each first admission leaves one unit. The suffix minimum says that a job still fits. Each next cheaper link advances by just one position. The three repairs examine 6, 5 and 4 jobs to make six admissions in total.

The audit generalizes this example with m budgets and t extra jobs. Make a descending list of multiples of g from g times (m + t + 1) through g, then append 1. There are n = m + t + 2 jobs. For each index j from 1 through m, ask for its cost plus a remainder between 1 and g − 1. The audit varies the remainder cyclically and shuffles the order by parity. Increasing g from 2 to 13 tests whether a remainder larger than the suffix minimum removes the problem.

In descending budget order the first lost admission is always j − 1, including the initial removal of index zero from the unconstrained plan. The next cheaper job is j. After it fits, every intervening job still costs at least g, while the last job always fits. Each answer is therefore exactly (j, n − 1). The repair probes every position from j through n − 1. Summing n − j gives **m(t + 2) + m(m − 1)/2 probes for only 2m admissions**. Even t = 0 gives quadratic probe work and linear output size.

## A bounded alternative

The independent demonstration in `audit.py` stores the minimum cost in each node of a binary segment tree. It sweeps budgets downward, popping a previous plan until its spend fits. The last job popped is the earliest admission lost. Earlier rejections still fail because the earlier spend is unchanged. Search after the lost job for the first affordable position, admit it and continue after that position.

The search ignores positions before its cursor, prunes any interval whose minimum exceeds the remaining budget and visits the left child first. Thus it returns the earliest eligible job in priority order. Only the paths to the cursor and the first hit can require a partial search, with at most a constant number of pruned siblings per level. A failed search follows only the cursor boundary. Each search takes O(log(n + 1)) work after linear setup. Each pop removes an initial job or a later admission once.

| Budgets | Extra jobs | Gap | Direct cost tests | Batch suffix probes | Tree build comparisons | Tree node tests | Plan pops |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 32 | 0 | 2 | 1,088 | 560 | 63 | 509 | 96 |
| 128 | 0 | 2 | 16,640 | 8,384 | 255 | 2,557 | 384 |
| 128 | 896 | 2 | 131,328 | 123,072 | 2,047 | 3,328 | 1,280 |
| 128 | 896 | 13 | 131,328 | 123,072 | 2,047 | 3,328 | 1,280 |

The direct and batch columns follow from the loops and the verified answers. The demonstration counts tree comparisons, node tests and pops separately. In each long-tail case the batch loop rejects 122,816 jobs. The tree makes 256 searches. These are different operations. The counts exclude sorting, dictionary handling, initial plans, tuple construction and the batch solver's prefix totals, jump links and suffix minima. They give no elapsed-time comparison.

On queues with cheap jumps or frequent consecutive admissions, tree traversal adds overhead. A next experiment could keep the cheap links until cumulative suffix rejections reach n, then build the tree for subsequent long skips. The same search applies to an offline map builder choosing optional assets by priority under several download caps. Costs must remain fixed as the assets are selected.

## Reproducing the checks

Run `python3 -B audit.py trial.py improved.py` with the two reviewed modules in that order. The audit compares exact nested types, values, order and multiplicity, then checks the saved replies again after all intervening calls. The tree demonstration joins every admission check.

* For admission and wrapping, enumerate all lists of length zero through five over 1, 2 and 4. Sweep every integer boundary with retries. Scale each unit by 2²⁴⁸, move each limit to the last integer in its scaled interval and reverse the requests. The same decisions must follow in reverse order. The references subtract from the remaining budget or row capacity.
* For hop counts, enumerate all 729 three-vertex directed graphs with each non-loop link absent, free or costing two. Add self-loops and dominated parallel links, reorder edges and reverse limits. Synchronous edge relaxation independently checks the complete distance vectors.
* Empty requests, repeated single limits, oversized items, thresholds at 2²⁵⁶ − 1 and paths trading delay for depth exercise the boundaries. The checks cover 748 admission, 744 wrapping and 1,466 graph batches. They exercise integer units and do not establish correctness for all inputs.
