# Reuse evicted values by deferring work on cache misses

A viewer refreshes 33 image tiles in the same order each time. Each refresh asks how many pixels fall below a new threshold. The viewer can reuse each tile's cumulative histogram. Suppose its cache holds 32 histograms and evicts the least recently used entry (LRU). Loading tile 33 evicts tile 1. On the next refresh, loading tile 1 evicts tile 2. This pattern can repeat indefinitely.

After the first refresh, the viewer could wait until it has visited all 33 tiles before building the missing histogram. Meanwhile, it can answer the other 32 requests before releasing one histogram to make room. In `experiment.py`, twelve refreshes produced 396 answers. Direct evaluation and a 32-entry LRU each built 396 histograms. Deferral built 33 on the first refresh and one on each subsequent refresh, for 44 in total.

## Separate recency from computation

Split each request into a key that determines an intermediate value and an argument that selects a result from it. A route planner can key a distance table by origin and look up the destination. A search tool can find all matching lines for a term once and select different excerpts.

Start with empty maps. Update the LRU order on every request, using a placeholder for a missing value. Move evicted values to a temporary dictionary so later rows in the same window can still use them. For each missing key, link its waiting rows through their vacant output slots. Keep the latest slot index even if the placeholder leaves the cache.

Close the window before another distinct missing key would exceed the pending limit, at a fixed row boundary or at batch end. Drop leftover evicted values first. Compute each pending value once, fill its linked slots and retain it only if its placeholder remains. When starting empty, limit the first window to the smaller of the cache capacity and the pending limit.

## Guarantees and costs

At each boundary, the cache contains the same keys, values and order as ordinary LRU. Every value present at window entry remains available throughout that window. Each computation therefore corresponds to a distinct LRU miss at the first request for a key absent at entry. For each key, deferral makes at most as many computations as LRU with the same capacity.

Use stable keys covering every dependency on an immutable snapshot. Intermediate values must be immutable. Computation and selection must be pure, total and independent of object identity. Each batch must be indexable and calls sequential. Output order is preserved. Evaluation order can change, so the method excludes immediate streaming delivery and observable side effects.

With ordinary constant-cost map operations, bookkeeping grows linearly with the number of requests. The route demonstration answered 3,840 requests with 416 breadth-first searches versus 3,840 for a 32-entry LRU. It used 24,801 logical map operations versus 11,488 and revisited 2,336 waiting rows. An 80-entry LRU needed only 80 searches. The trade depends on the cost of the avoided searches and the space available for whole tables.

The tests allowed 32 retained values across both maps, one transient result, 48 pending keys and 1,024 unfinished rows. In one batch, a cycle of 81 keys repeated eight times forced 648 computations for 648 rows, matching the 32-entry LRU. Raising the pending limit to 49 reduced that count to 81. A larger cycle can defeat the new limit. The memory needed for 32 values depends on their individual sizes.

## Sharing contiguous results

A related test in `trial.py` groups overlapping ranges, renders each connected span once and slices it back into the requested views. The three programs calculate displacement vectors for motion clips, escape lines for HTML previews and convert RGB strips to grayscale. The adverse case shuffles short disjoint clips. Sampling the first eight requests can avoid sorting when overlap looks unlikely, but a disjoint prefix can hide later reuse.
