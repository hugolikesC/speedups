# Spending cache credits once per batch

Two independent caches map source keys and intermediate integers to final values. Each stage evaluates its distinct misses once per frame. Expansion restores order and duplicates. At capacity zero both stages use only temporary tables.

## Admission during a sweep

Fresh entries start cold. Reuse in a later batch earns one credit. Pin all current hits before choosing victims, so a request at the end of a sweep can protect its entry. Duplicates earn no extra credit.

When distinct misses exceed free slots by D, evict up to D absent cold entries and age up to D absent credited entries back to cold. These aged entries normally survive the batch. For example, an eight-slot cache with four credited entries retains those four through a sweep of twenty unrelated keys and admits four newcomers. A second sweep can replace the survivors. A rotating slice of misses fills available slots. Rejected keys use temporary storage only.

If the whole batch fits and at least three quarters of distinct keys hit, evict newly aged entries as needed to complete it. This lets a sparse edit replace a stale key even when every entry had credit.

## Correct reuse

A watched entry normally records each distinct field read. A reverse index identifies affected keys. Unchanged replies force a deterministic callback down the same path. Recomputing a key replaces its dependencies.

With previous stock, at least 32 source misses and less than one eighth overlap, new admissions skip tracing. Any effective field change invalidates them all. This can waste work on the next local edit. **Count invalidated keys still in demand as overlap.** Otherwise a stable batch with edits could look like a new sweep forever. This distinction transfers to other runtimes choosing between coarse and precise invalidation.

Save an ordered frame only when its length fits and all keys remain resident. Matching items with no affected keys reuse the immutable reply. With matching items and invalidations, each removed key freed its own slot. Refill those slots directly.

For small k on eligible saved frames, keep up to 32 extra leaders. Under descending score and ascending position, every unchanged outsider falls strictly below the old last leader. On sparse edits rank the previous leaders and changed positions together, retaining a prefix meeting the old cutoff. Rebuild if fewer than k qualify or edits are dense.

## Costs and limits

Grouping, admission and expansion take expected amortized O(n) work for n positions under ordinary hashing and unit-cost integers. Add callbacks, field updates, coarse invalidations, reverse lists visited and dependency edges added or removed. Replay still compares tuples and may promote keys once. Ranking from scratch takes at most O(n log n) using a heap or stable sort. Repair scans values and sorts at most k + 32 + e candidates for e edits.

Capacity C and F fields require O(F + C) persistent slots plus dependency indexes of up to O(CF) slots. Temporary space is O(n) plus invalidation sets and trace scratch space. Cheap unique inputs can favor direct evaluation. Large integers, hash collisions and repeated sweeps can raise costs. Thresholds are heuristic and victim order offers no fairness guarantee.

The checks compare saved tuples with direct evaluation and independently sorted positions. They also cover credit survival, trace refinement, tied leader replacement, input preservation, capacity and dependency indexes.
