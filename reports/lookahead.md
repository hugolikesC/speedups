# Which result would you evict?

A dashboard shows 18 trays in the same order each time. Its cache fits 16. By the time the first tray appears again, ordinary least recently used eviction has often discarded it. Computing that answer again can push out the next one the user needs.

On one run of this [workload](../benchmarks/changes/J/README.md), the dashboard requested 864 answers. The usual policy, LRU, needed 844 evaluations. Using only the list already in hand reduced that to 206. On Python 3.15 the change cut time from 5.17 ms to 1.52 ms. Simply recomputing every answer took 3.23 ms. Another policy, evicting the most recent answer, took 1.47 ms. The gap to that last comparison is small and favors the simpler policy.

## A guarantee about each request

The [list policy](../benchmarks/changes/retest/lookahead/README.md) knows which trays are coming up in the current view. On a full miss it removes the oldest resident with no use left in the list. If every resident will be needed again, it removes the one whose next use is farthest away. It sees no future updates or lists.

Suppose the policy evicts a tray it will need again. Before that tray returns, the request that caused the eviction and every other resident will have appeared. That makes 16 distinct other trays. Ordinary LRU has no room to keep the evicted tray either. A related argument for entries with no remaining use shows why the two policies end the list in the same state. Future edits therefore invalidate the same entries in both.

Every hit under LRU stays a hit at the same position. The result even covers expensive and cheap requests mixed together. Each avoided call saves its own cost. It assumes equal slots, compulsory admission, a stable snapshot within each list and complete invalidation when inputs change. The [prior work](../benchmarks/changes/retest/lookahead/README.md#prior-work) on paging establishes closely related results.

## How far ahead to look

One step is sometimes enough. Suppose the oldest entry is the very next request. Use the second oldest as the victim instead. The next request hits and the two policies have the same recency order again. This can cut the number of misses in half. It can also do nothing when the valuable reuse comes two positions later. The [short-window analysis](../benchmarks/changes/retest/window/README.md) covers policies that vary the window and the number of candidates at each eviction.

This difference can be arbitrarily important if one missed answer is very expensive. A policy that minimizes the number of calls may still choose the wrong call to avoid. The [weighted example](../benchmarks/changes/retest/window/PAIRS.md) finds the most valuable set of independent pairs in a single pass over the LRU trace of the batch.

## Why a saved call can still lose time

Across the two suites and both seeds at 16 slots, the full list policy reduced evaluations on 44 of 48 observations and tied on four. Calls fell from 126,324 to 108,888. A policy with every future edit and request available could finish in 103,599 calls under the same admission and invalidation rules. The list policy closed about 77% of the gap without seeing the next frame.

On the first suite, the [controlled timing comparison](../benchmarks/changes/retest/clocks/RESULTS.md) on Python 3.15 took 212.61 ms with ordinary LRU and 194.31 ms with full list lookahead. The one-step rule took 214.37 ms. Direct execution took only 61.41 ms. Many individual computations were cheaper than recording and maintaining their dependencies. Even the best possible eviction policy would still have had to perform most of them.

At 256 slots the usual policy already reached the lowest possible number of evaluations on each observation. Looking ahead saved no work there. The useful place to test this idea is a recurring view whose answers are expensive and whose active set is a little larger than the capacity. Include both direct execution and the existing cache in the comparison.
