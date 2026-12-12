# When saving 1,151 calls makes the program slower

A batch of highlighted queries contains repeated lines. A cache holds the sixteen most recently requested results. Every time a new line arrives, one old answer must make way. What happens if eviction waits until the end of the batch?

On one [highlighting trace](I/README.md), 558 requests required 187 evaluations with ordinary least recently used eviction, or LRU. Deferring eviction reduced that to 77. On Python 3.15, elapsed time went from 0.58 ms to 0.32 ms. Directly processing every request took 1.50 ms. The second seed showed a similar pattern.

This is one of the successes. It is also unusual.

## The comparison we chose in advance

We [selected](PLAN.md) a simple dictionary that updates the order of its entries on every request and keeps all the answers needed inside a batch. When the batch ends, it discards everything except the last sixteen distinct IDs. That gives exactly the next starting state ordinary LRU would have left. The key advantage is that requests near the end of a list can keep using answers that would otherwise be gone.

All twelve applications ran with two seeds. The [measurements](RESULTS.md) include construction, every lookup, all evaluations, the final trim and the ordered outputs. Across 36,465 requests, the dictionary reduced the number of evaluations from 26,612 to 25,461. Yet it took 20.75 ms against 19.79 ms for the built-in cache. The primary comparison lost on twenty of the 24 observations. Raising the cache limit to 64 let the built-in cache win on all 24.

The result makes sense once we include the work paid on every position. The saved calls were worth less than the extra bookkeeping. Even the version that always computes the answer directly was faster than caching on some streams. It took 27.06 ms overall.

## Could another eviction policy do better?

The [certificates](BOUNDS.md) answer this question in evaluations. At the start of each batch, every distinct requested ID missing from the cache requires one computation. Keeping all new answers until the end attains that minimum. A different policy with the same boundaries cannot save another call.

Suppose instead that the cache can never hold more than sixteen answers, even during a batch. It has to admit every miss, serve requests in order and never retrieve discarded answers from the output list. Under those restrictions, the [best strict policy](E/README.md) needed 25,472 evaluations. That is just eleven more than the minimum with temporary space. Only eleven of 1,196 lists in the suite required that extra work.

This reasoning assumes the service has to answer one list before receiving the next one. If the producer can group requests, [different boundaries](greedy/README.md) can change both work minima.

## A second question about memory

A correct sixteen-entry dictionary can still leave a reference to an entire old output list in a suspended Python generator. The [lifetime audit](lifetime/README.md) showed that 48 additional answers remained reachable after the caller dropped a list of 64 distinct results. The original method failed this stricter release requirement. We kept it in the timing tables, which intentionally retain all results, and tested the fix separately.

The [package](package/RESULTS.md) releases its own reference to the list at handoff. It checks input types too. The retimed application suite took 20.98 ms against 19.66 ms for built-in LRU. On two additional tasks using public Git history the package won by a smaller margin, 1.96 ms against 2.08 ms at sixteen entries. At 64 entries that advantage disappeared on Python 3.15.

The [seventeen-key cycle](cycle/SUMMARY.md) is a useful stress test for eviction. It is a poor forecast of performance on ordinary applications. Check how many keys actually return while they are absent from your cache and measure what it costs to recompute them. Those two numbers tell you much more than the total number of repeated requests.
