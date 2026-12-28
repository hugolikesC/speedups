# Validating cached results in groups when preview lengths change

An invoice preview shows the first few orders in a fixed list. A national promotion ends and regional offers take its place. Some regions still have the same discount. If the preview shows only the amount due, a region's discount in basis points is enough to decide whether its cached amounts remain valid. If it also prints the promotion source, that source must be part of the cache key.

## Why a short preview complicates reuse

Suppose eight orders in one region have cached prices at a 5% discount. A smaller preview shows only the first three of those orders, now at 6%. Recording 6% for the whole region would mislabel five prices. If the next preview asks for six orders at 5%, only the first three need recalculation. All eight prices then agree with the original discount.

Orders from different regions may be interleaved. Scan the list once to index each region's positions in increasing order. The first n orders in the full list always contain a prefix of each region's own list. This property lets the cache describe consecutive positions within a region as runs, even when those orders are far apart on screen.

## Maintaining the cache

Keep a stack per group with the earliest run on top. Each entry stores the decision key and the exclusive end of the run in group order. The preceding end supplies the start. Positions beyond the last run have no cached value.

Compute the key once per group present in the request. Skip each matching run and rebuild only missing or mismatched values up to the requested boundary. Pop consumed runs. When a request ends inside a run, retain its original end so the unrequested tail keeps its key. Merge adjacent runs with the same key. Return an immutable tuple in the original order so later requests cannot change earlier replies.

This requires fixed records, group membership and order. Each result must depend only on the record and the group's key, independently of preview length. The application supplies complete keys and pure functions that always return immutable values. Requests run one at a time. Filtering or reordering records can invalidate the position index.

## Costs and evidence

For N records, setup indexes N positions and allocates N empty result cells. The first request computes every value it returns. The cache retains at most N runs and N result references, plus the index and the values themselves. Each group visit pushes at most one run. Every key comparison either pops a run or ends that visit. From an empty cache, this bounds key comparisons by twice the number of group visits. Constructing each reply still takes work proportional to its length.

The invoice test in `experiment.py` returned 68,880 items across 48 requests. Direct evaluation computed all 68,880 amounts. Both a cache checking each record separately and the run cache computed 2,372 amounts. The record cache checked 68,880 keys. The run cache made 388 key comparisons and 2,768 position tests, with 20 pushes and 12 pops. These counts include the cold start. Both caches produced the same ordered replies as direct evaluation.

The same approach can group text by font when several viewport widths yield the same line length or trips by route when water levels select the same detour. Reuse depends on the workload. Alternating two settings on every full request forced the run cache to rebuild all 4,608 requested items. Cheap calculations and small groups can also leave little work to save.

## Further applications

The variant in `trial.py` can retain a growing prefix for each setting in a group. It tracks how much of the active view is valid and restores earlier versions on demand. Space grows with the distinct record and setting pairs retained. The programs preview carton counts by supplier, count selected event codes in factory logs and shorten catalog titles by section. An adverse scan selects a new event code for every machine family on every request.
