# Reusing post results across different source keys

A complete rewrite can produce exactly the same sequence of intermediate scores. The transferable optimization is to retain aligned tuples of scores and post results and defer building a lookup table until there is evidence of reuse. This works whenever the intermediate value fully determines the downstream result.

## Choosing how to reuse work

Only keys selected for evaluation reach the post stage. An equal score tuple can immediately reuse the entire result tuple. For a different tuple of comparable size, probe the previous scores for the first new score and, above 24 entries, the middle one. If both requested probes succeed, build a dictionary from the old pairs. If the batch shrinks by more than a factor of four, carry over just the last 24 pairs to limit setup for a small edit.

Small batches use dictionary lookups. Larger ones sample adjacent pairs at intervals of one twelfth of the batch length, rounded down. When distinct scores absent from the table exceed seven eighths of sample entries, map post directly. Save the aligned tuples if they fit, otherwise retain at most a sample of pairs. On the other path, compute post once per distinct missing score and gather results in order. Sampling controls the strategy. All hits require exact integer equality.

For example, the first three plain frames in the phase check contain 288 disjoint keys in consecutive groups of 96. With capacity 96, the code implies four post calls for scoring modulo four, 96 for modulo 96 and 288 for the injective affine score. Direct evaluation uses 288 calls in each case. The latter two cases avoid building a full post dictionary.

## Correctness across frames

Each stream copies the fields and caches final values by source key. A rewrite with under one eighth overlap evaluates all distinct keys. An effective field edit without dependency information also forces full evaluation. If at least half the keys recur on that edit and all distinct keys fit, record each field's readers. Unchanged reads force a deterministic callback down the same path. Recompute affected readers after applying every replacement, removing their old dependencies and recording new ones. Dropping tracking makes the next effective edit invalidate all keys again.

Gathering restores duplicates. Ranking selects positions stably in decreasing score order. An identical frame with no effective changes reuses its immutable answer. After retracing on identical inputs, unchanged outputs also suffice. If every affected key stays strictly below the old winning cutoff both before and after, the winning positions and their order cannot change.

## Costs and limits

For N positions, capacity C and F fields, ordinary hashing and fixed size integers give a conservative expected O(N + C + F + FC) work bound before callback work and ranking. The FC term covers scanning or retiring reader sets. Tracing adds expected constant work per read. Ranking uses a linear scan for one winner, O(N log(k + 1)) heap selection for small k or O(N log N) sorting. Comparing equal frames can still scan N positions.

Persistent state holds at most C keys, C intermediate entries, one bounded frame and reply, F fields and up to FC reader memberships. Temporary storage adds O(N + C + F + FC) in the worst case. Zero capacity retains only fields between calls. Periodic samples can miss reuse, probes can trigger a wasted table build, and even dropping a large vector can cost linear work. Cheap callbacks, frequent dependency changes, very large integers and hash collisions can all reduce the benefit.
