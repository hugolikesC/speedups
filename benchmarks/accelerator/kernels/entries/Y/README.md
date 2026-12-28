# Stop propagation at the final score

The source cache maps each key directly to its final integer. A separate cache maps raw scores to postprocessed integers, so unrelated keys can share the second stage. All state belongs to one stream.

## Track only the branch taken

The processor copies the fields at construction. A field gets a subscriber set on its first read. One reusable read function marks each cell on its first access during a score call. Repeated reads return the value without adding another edge. The recorded cells become the key's reverse links and the marks are cleared.

An actual field change removes each subscriber from the source cache and from all of its other subscriptions. Overlapping edits therefore retire a key once. All replacements finish before any recomputation. If every value a key read is unchanged, deterministic execution must take the same branches and return the same value. Dormant invalidated keys can wait until requested again.

## Reuse a complete answer

For a repeated, retained frame the processor recomputes affected active keys and records fresh dependencies even if the final integers agree. In the threshold check, switching branches moves a raw score from 105 to 140. Both give 1 after floor division by 100. Later the newly selected field drops below 100. Keeping the old dependencies would miss that change. Of 64 raw score edits, only two change either expected reply in this example.

Equal final scores preserve the map. For top k, an edited key can also change freely below the last winner's score. A tie at that score is harmless if every occurrence is later than the last winner. The processor checks this with a set of keys in the inclusive prefix, built only on demand. When all changed keys pass, the winners and their ordering are intact. Otherwise a stable descending sort of positions restores the exact order, with a first-maximum scan for one winner.

The transferable rule is to refresh subscriptions before deciding whether to propagate an edit. An opaque postprocessor requires no special knowledge of thresholds or monotonicity.

## Costs and limits

With ordinary hashing, setup copies F fields. An update visits supplied fields and the old dependency edges of invalidated keys. Recomputing adds callback costs, one lookup per read and registration per distinct read. Set scans can include empty slots. Comparing fresh equal tuples costs O(n) for n positions. A repeated frame may need a one-time O(n) membership index if the cache contains older keys, and another O(n) prefix index for boundary ties.

Rendering takes O(n) lookups plus misses and up to O(n log n) for ranking. Capacity C bounds each cache and the retained frame separately. On overflow the source keeps keys from the final C positions and rebuilds subscriptions, scanning previously read fields. The post cache keeps the newest half of C insertions rounded up. Compaction also pays for clearing discarded tables. Zero capacity shares work only within a frame.

Persistent space is O(F + C + FC) in the worst case including subscriber storage. A frame with D distinct keys may add O(C + n + DF) temporary space including old scores and compaction. Integer size affects storage, hashing and comparisons. Cheap callbacks, frequent order changes, high fanout and frames longer than C can leave little work to skip.
