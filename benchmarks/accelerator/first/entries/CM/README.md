# Track field reads on demand and reuse a stable top k

The function returns the final values in request order when k is zero. For positive k it returns positions in decreasing order of final value, breaking ties by earlier position. Every call starts from the supplied fields and discards its working state on return.

## Deciding when to record reads

A single frame takes the local path. This path evaluates both stages directly unless the first 16 positions contain at most 12 distinct items. In that case it evaluates the distinct keys and gathers their answers back into position order.

For several frames, the function can reuse a complete reply when the items match and no field changed. To decide whether to start caching individual results, it checks whether two positions near the quarter points of the next batch occur in the current batch. An exact repeat with no updates needs no such setup. The probes inspect only supplied keys. They never run callbacks. A missed prediction changes the amount of work.

When caching, each requested item gets a final value. For watched scores, reading a field adds the item to a set for that field. A field gets its first set on its first tracked read. Plain scores need no subscriptions.

## Handling edits and ties

An effective change takes out the set for that field. The union of those sets covers every cached item that could change. If none of the previous reads changed, a pure score sees the same answers and follows the same branches. Recomputing an affected item registers its new reads. Old memberships in other sets can cause extra work after a branch changes. They cannot hide a required update. An affected key missing from the new request loses its cached value without a callback.

With the same item order, the function can keep the entire reply if all affected final values stayed equal. For a ranking it can also keep the reply if every changed value started and ended strictly below the previous kth value. The winners and all their ties then remain intact. Even a change below that cutoff is saved for future frames.

For example, with values 4, 9, 8, 6, 6 and k equal to three, positions 1, 2 and 3 win. Reducing the first value to 2 preserves that result. Raising it to 6 requires a new comparison because position 0 now wins the tie. A fresh ranking uses the first maximum for one winner or a stable descending sort for several.

## Costs and limits

A changed field whose recorded set covers at least half the cache causes a reset. The function remembers one such field and uses local evaluation on further edits to it. Empty requests, a cache larger than four times the current batch, or two misses when probing an existing cache can also discard stored work. These are heuristics. A popular field can stop mattering after a branch changes, and a queue can be reordered so both probes miss most of the actual overlap.

For n positions, overlap checks, tuple comparison and gathering each cost at most linear work. Cached batches with a new order also build a set of keys. Under usual hash costs, subscription work scales with reads and invalidation with the affected set sizes. Memory includes the field values, cached results, retained item and field pairs and returned tuples. Rebuilding a ranking can cost O(n log n). A cheap callback, a short stream or frequent large edits can make the bookkeeping more costly than direct evaluation.

The checks compare every reply against independent evaluation at every position with a full sort for ranking. They cover both score signatures, repeated reads, changing branches, ties at the cutoff, empty batches, signed large integers and seeded variations.
