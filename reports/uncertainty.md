# When a 10% search guarantee breaks

A maintainer has a favorite way to search a project. Start at the top of the file tree, proceed in path order and stop at the first match. Another order may find an answer sooner. How far can it deviate while guaranteeing at most 10% more work than path order on every possible query?

In our [archive of 338 files](../benchmarks/weighted-search/README.md), a planner using exact byte counts produced an order that came within 9.14% of path order in the worst case. Suppose each file can now cost anywhere from its original size to twice that amount. The old order can spend 18.28% more. A [new plan](../benchmarks/weighted-search/uncertain/RESULTS.md) respects the original cap, with a worst excess just under 10%.

## Is the extra cost shared?

The answer changes if one unknown multiplier applies to the whole project. Doubling every file's cost doubles the work of every search. All ratios stay the same and the original plan still meets its guarantee.

This distinction matters for a fixed charge per file too. Consider a charge of up to 4,096 units on top of each size. We compare eight ways of sorting files. For each query we charge the candidate for the files it visits and compare that total to the cheapest of the eight orders on the same query. We want the smallest possible worst ratio using one fixed order. For now drop the separate cap against path order.

If every file has its own charge, the plan designed for byte counts alone can cost 26.81 times the best rival. Optimizing for [independent intervals](../labs/ranked_search/weighted/uncertain/README.md) brings the sharp ratio down to 16.49. If the charge is identical for all files, a [shared cost model](../labs/ranked_search/weighted/scenarios/README.md) gives 9.36. Using the independent plan under shared costs gives 10.53. A more accurate description of what can vary buys a stronger guarantee.

There is a quick check for independent doubling. Every fixed order sees its worst excess over a rival double. To keep the excess within 10% under that uncertainty, solve the original problem with a stricter limit of 5%.

## What the guarantee costs

Restore the 10% cap against path order. With independent charges up to 4,096, even the best eligible order has a worst ratio of 1,126.11 against the best of eight. One ordering can find a cheap match almost immediately. A plan obliged to stay near path order may pay for many earlier files before it can reach that same match.

The 32 recorded queries in the fixed archive tell a different story. At their original byte costs the plan optimized for independent charges without a cap visits 24.76 million bytes in total. The nominal plan visits 24.50 million. Improving protection against the most expensive possible mistake can increase the work on the recorded searches.

## How to audit an optimum

For any query, take the first matching file in a rival's order and remove the other matches. The rival pays the same and the candidate might pay more. This reduces an enormous set of possibilities to single-file queries. With independent uncertainty the audit can put every file in the rival's prefix at low cost and all other files at high cost. With shared uncertainty only the two common endpoints need checking.

A proposed order gives one side of the answer. A subset of files gives the other. Some member has to finish last among that subset. Try each candidate for that position. Whichever one it is, its completion must include at least the entire subset. This certifies a lower bound without enumerating permutations. In all 30 problems the bound matches the achieved ratio.

The [reproduction script](../benchmarks/weighted-search/uncertain/archive.py) uses rational arithmetic, then rounds for display. The cost ranges illustrate modeling choices. They were never measurements of actual storage latency. This analysis assumes every file has one cost shared by all orders and that every search pays for a matching file in full.
