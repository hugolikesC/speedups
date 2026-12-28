# Reusing scores across field edits

A single frame needs no dependency index. The first 32 positions decide whether to group equal items. If at least a quarter of that sample repeats earlier positions, a dictionary evaluates each distinct item once and expands the answers in input order. Otherwise the loop evaluates each position directly. The sample only affects cost. For example, a long cycle of distinct items can hide most repetitions from the sample.

## Changing fields

For longer jobs the cache stores the final integer for each item. While scoring an item, the reader adds it to a set for each field read. Consecutive reads of the same field skip the repeated insertion. Each read still returns the current field value. A cursor looks ahead to the next nonempty patch using only patch lengths. Once no patches remain, new evaluations need no tracking.

Every actual replacement removes the set for its field and marks its members for reconsideration. All replacements take effect before any evaluation. A marked item absent from the request loses its cached value. A present one is evaluated with its new reads, even if its answer stays equal. For example, switching between two equal prices can change which price to monitor. Old memberships on other fields may cause extra evaluations until those fields change.

This works because all changing inputs pass through the reader. If every recorded field still has its value, a deterministic score follows the same branches and obtains the same result. Repeated items therefore share one computation. An equal item tuple can also reuse the previous reply when no relevant field changed.

## Bursts and ranking

When another patch follows immediately, the code can discard the index and compute the current frame from scratch. It does this when the cache is empty and the next patch covers at least half the fields, or when the number of marked items reaches three quarters of a populated cache. A fresh reply remains valid for identical items until an effective edit. The next calculation can resume tracking. These choices may waste work when a wide patch merely restates values or obsolete memberships inflate the count.

For fixed positions, a changed value strictly below the previous last winner both before and after the edit cannot affect the top positions. The cache still receives its new value. Any change touching or crossing that boundary triggers a fresh ranking. Stable descending sort preserves earlier positions on ties. For one winner, the first maximum suffices.

## Costs and limits

With ordinary hash behavior, indexing takes expected constant time per read plus integer and string costs. Each removed membership was installed by a read. Storage includes the fields, distinct cached items, recorded field and item pairs, current positions and replies. Unrelated requests can grow the cache over the job. Comparing two equal requests can still inspect every position. Rebuilding a reply takes linear work in positions plus any new evaluations and up to O(n log n) work for sorting n positions. Cheap callbacks, frequently changing shared fields and large disjoint batches can favor direct evaluation. The checks compare complete tuples against fresh evaluation and full sorting without measuring performance.
