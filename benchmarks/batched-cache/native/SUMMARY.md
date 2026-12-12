# When a compiled cache beats the built-in one

A search page requests 558 highlighted lines in 30 lists. Python’s regular cache of 16 answers computed 187 highlights. Waiting until a list was complete before evicting old entries reduced that count to 77. A compiled loop served the page in 0.252 ms against 0.567 ms for the built-in cache. This was one favorable case. Could the same method help on a mix of applications?

The [earlier test](../SUMMARY.md) left an awkward result. A Python dictionary with delayed eviction saved 1,151 calls overall, yet it lost to the built-in least recently used cache, or LRU. That suggested two separate questions. How much time can we save by moving the same loop into C? And how much does its internal bookkeeping matter?

## Two ways to do the same work

We [selected flat](PLAN.md) before measuring. It deletes and reinserts a dictionary entry on each hit to keep the most recent ID last. At the end of a list that overflows, it scans the dictionary and copies the last 16 entries. The Python wrapper calls C once per list.

The second implementation, [chain](chain/README.md), uses its own hash table. Each occupied slot points to the next older and newer slots. A hit rearranges these links. A trim follows them to the entries worth keeping. The loop also makes a tuple of the current IDs so that it can safely call back into Python.

Both loops return the same ordered lists. They call the evaluator once for each distinct ID missing when a list arrives. The answers remain available until the list ends. Between lists, the retained IDs and their order match LRU. The caller must be able to share answers and afford temporary space beyond the permanent limit.

## What the clocks say

For twelve applications and two seeds on Python 3.15, the [sum of stream medians](RESULTS.md) was 27.04 ms for direct evaluation, 19.74 ms for LRU and 21.16 ms for the packaged Python routine. Flat took 18.93 ms. It won the primary comparison by about 4% and beat LRU on 14 of 24 observations. With 64 entries it lost all 24.

Chain took 17.14 ms at 16 entries, about 13% less time than LRU. It beat LRU on all 24 observations on each of Python 3.10, 3.13 and 3.15. [Omitting each application](sensitivity/RESULTS.md) in turn left the ratio on 3.15 between 1.119 and 1.174. At 64 entries the total still favored chain on all three versions, with three individual losses among 72 comparisons. These are related observations on one machine.

Direct execution remains a serious alternative. It beat chain eight times in the primary mix on 3.15. A restock stream made 945 requests, all misses for both caches. Direct took 1.336 ms and chain took 1.374 ms. Faster bookkeeping can shrink the price of a miss, but it cannot make those lookups useful.

Every measured result was checked against a direct answer. A [separate replay](audit_native.py) recomputed calls at each boundary across 384 method and stream combinations on each interpreter. Deliberately altering a reported work count, an input fingerprint or a timing order caused rejection.

## What the measurements exclude

All twelve applications were familiar when we chose the methods. Two [additional workloads](transfer/README.md) use text and identifiers from public files. On 3.15 with 16 entries, their combined time was 8.50 ms with LRU and 7.91 ms with chain. They represent plausible viewing orders, without evidence about how often people use those views.

The timers include fresh caches and all output lists. Compiling chain once took 140 ms on 3.15. At 2.59 ms saved per complete application mix, it would take roughly 55 repetitions to recover that cost alone. A prebuilt copy changes that calculation. File preparation and module loading are outside the comparison.

The [next test](confirmation/PLAN.md) gives a larger built-in cache as many permanent slots as chain uses at its busiest point. That comparison distinguishes the value of temporary space from the benefit of a different implementation.
