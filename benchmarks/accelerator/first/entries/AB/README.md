# Decide which results to keep while answering the first requests

An item lookup can skip both callbacks. A second lookup by raw score can skip post even when every item differs. Both start empty for each job. The two decisions use different denominators. For example, if 32 positions name 24 items and those items yield three scores, there were eight item hits and 21 raw score hits. Every value computed to obtain these counts goes into the actual reply.

For a single frame longer than 64 positions, the first 32 positions decide how to process the rest. A table survives if at least one quarter of its lookups hit. Either, both or neither can survive. When both are dropped, a plain calculation continues with two nested maps. A shorter single frame uses the tables throughout or goes directly through the callbacks at 12 positions or fewer. A single frame containing just one repeated key needs only one value, and the ranked answer follows from position order alone.

For several frames the decision waits for the first two nonempty frames requiring evaluation. This gives distinct items in one frame a chance to recur in the next. Table growth after invalidation counts misses without a counter on each lookup. Repeated layouts can reuse an answer when no cached dependency was invalidated. Equal value sequences can reuse a ranking even after edits.

## Correctness and costs

Watched calculations record each item under every field it reads while the item table is active across frames. Editing a field removes those cached answers before any evaluation. A branch switch records the newly read fields even if the output stays equal. An obsolete edge may cause an extra miss until its field changes. Raw scores are safe to share because post depends only on that integer.

The first maximum wins for one place. When k covers at most a quarter of the frame, the code checks whether all winners can tie at the maximum. If so, successive index searches resume after the previous match. Otherwise a stable descending sort preserves tie order.

With ordinary dictionary costs, mapping takes linear work in requested positions plus callback costs. Removing dependency edges is charged to earlier reads. Ranking takes linear work for the maximum shortcut and O(n log n) worst case for n positions. In addition to replies and a frame of temporary storage, retained tables can grow with distinct items, distinct raw scores and recorded field edges within the job.

A unique prefix can hide later repetition. A repetitive prefix can retain both tables during a long run of misses. Cheap callbacks, broad edits and many distinct scores can make table construction and dependency tracking cost more than direct evaluation.
