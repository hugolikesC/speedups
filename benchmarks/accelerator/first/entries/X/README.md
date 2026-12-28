# Reuse final values across one job

A dictionary maps each integer item to its final result. Each miss computes both stages once and saves one integer. A batch gathers results with map over the dictionary lookup. Repeated positions need no separate list of occurrences. A returning item can hit even after many intervening batches. All state belongs to the current call.

## Changing fields

For watched jobs each field read adds the current item to a set for that field. The set is created on the first read. A single frame needs no such sets. An edit that changes a value evicts the listed items before evaluating the new frame. When a set is as large as the cache, both the cache and the index are cleared.

A surviving result had no changes to any field used during its calculation. A pure callback will therefore make the same reads in order, including the same branch decisions. After an eviction, an item can remain in the sets for other fields. These old entries can cause extra evictions, which saves the cost of maintaining a second index for removing them.

## Repeated answers and ties

If the ordered items match the preceding frame and nothing was evicted, the entire reply carries over. For ranking, even different items can give the same tuple of final values and keep the previous order.

For a page of at most a quarter of the batch and a cache smaller than the batch, the largest cached value bounds every current result. The search for its first k occurrences resumes after each match, so it scans at most one batch. Finding all k settles the page in tie order. An absent or infrequent maximum triggers a fresh selection, using the first maximum for one position or a stable descending sort for a larger page. The quarter cutoff limits speculative work and is a heuristic.

## Work and limits

The counting check uses four batches of 512 positions with eight repeating keys. Full recomputation calls each stage 2,048 times. The plain case needs eight calls per stage. The watched case needs twelve, including four recomputations after the field for odd keys changes. These counts exclude dictionary operations, invalidation and ranking.

Under typical hashing, gathering costs linear work in the batch size plus the missed calculations and their field reads. Each visited dependency was recorded by a read. Ranking costs at most a full sort. Storage includes cached keys, distinct recorded field and key pairs, field state, a linear batch workspace and replies. Entries can accumulate across the job. Cheap unique inputs, broad edits or many reads per miss can make direct evaluation preferable. A maximum from an earlier batch can also waste a scan.
