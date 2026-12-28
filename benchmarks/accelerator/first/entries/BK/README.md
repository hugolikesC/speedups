# Choosing when to track repeated work

A job starts with empty tables. There is no trial run. A single frame shorter than 16 items uses a direct two-stage calculation. For other frames the planner counts distinct keys missing from its current table. If those misses cover at most three quarters of the positions, it computes each miss once and gathers the results in request order. This also works for a first frame full of duplicates.

An overlapping order can justify tracking before there are many hits. When at least half the current keys appeared in the previous order, the planner can build a table from the previous keys and final values if the fields stayed fixed. It limits this reconstruction to previous orders at most three times the current length. A watched table built this way has no read history, so any effective edit expires it. Otherwise a returning key set can start fresh tracking when another frame remains.

## Handling shifts

Each tracked score subscribes its key to every field it reads. A replacement invalidates subscribers before any scores run. With unchanged replies to all earlier reads, a deterministic score must follow the same branches. A new evaluation records the new path, even if its final answer matches the old one. Old subscriptions to other fields can cause extra invalidations. They cannot preserve a stale result.

If an edit removes more than half the table, the planner drops the rest and skips tracking for three calculations including that frame. Within-frame grouping remains available. The next frame needing work also discards the table if accumulated admissions exceed the larger of 128 and four times its length. This limits stale subscriptions and allows a small working set to replace a large one.

The second stage sees a different distribution. For at least 12 required scores it samples at most 32 of them at regular intervals. If at least a quarter of the sample can share postprocessing, the planner groups the full batch of scores by exact integer value. These answers remain valid across field edits because only the raw score enters this stage. No sample result substitutes for an unchecked key.

## Ordered results

A repeated layout with full coverage needs only the missing keys. If a small repair leaves all their final values unchanged, the previous immutable answer survives. A ranking also survives when every affected value stays strictly below the old kth value. A tie can change the winning positions and goes through normal selection. The planner retains the current values even when reusing a ranking.

A single winner uses the first maximum. A small winning set uses stable heap selection. Otherwise a stable descending sort preserves ascending positions on ties. Every occurrence participates, including repeated keys.

## Costs and limits

Under ordinary hashing, grouping and ordered gathering take linear work in the frame length in addition to callbacks. Subscription work follows actual reads and invalidated links, and each removed link was previously inserted. Ranking costs up to a full sort. Tables use space proportional to peak frame length plus stored key and field pairs, potentially the product of keys and fields. Complete returned tuples also cost space. Large integers and hash collisions can increase costs.

The thresholds are heuristics. A regular sample can miss a change in the score distribution. Cheap unique calculations still pay for key counting and temporary tuples. Rapidly alternating broad and narrow edits can disable tracking just before reuse would help. The direct comparison checks cover both arities, changes of branch and distribution, order changes, boundary ties and empty jobs.
