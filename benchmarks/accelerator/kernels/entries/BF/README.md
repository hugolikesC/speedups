# Conditional reads and deferred eviction for repeated scans

A source entry holds its final integer. A separate table maps intermediate integers to final values. A tuple gather looks up every position in order and computes each missing key once per frame. Ranking uses the first maximum, a stable heap selection for small k, or a stable descending sort of positions. Equal scores retain input order, including duplicate keys.

## Recording only useful reads

Each watched field holds a value, a mark and an optional set of subscribers. A reusable reader marks each field on first access during one score calculation and appends it to a short list. On return, the kernel saves the list as a tuple for that key, adds reverse subscriptions and clears the marks. Entries that will expire this frame use a reader without recording.

A changed value removes its subscribers and all their links, so a second change cannot remove the same key twice. Equal replacements do nothing. For a surviving key, determinism gives the same first read and result, then the same next read by induction. This proves the entire path stays valid, including paths with no reads. A miss discovers the current branch after all replacements. An exact repeat of the last ordered input can reuse its immutable answer if every entry was retained and no source has since been invalidated.

## Keeping a cyclic scan resident

For each table, fill vacant slots and let further misses spill into temporary entries. Insertion order identifies the spill suffix at frame end. This guarantees residency decisions before invoking the reader. The runtime can omit dependency tracking for overflow even when those keys appear many times in the frame.

After C accumulated spills at positive capacity C, mark the residents as cold. Starting next frame, remove observed keys from this set. Source observations use one set difference against the frame. The intermediate table observes only score misses. End observation when all residents have appeared or at a frame boundary after at least 2C lookups. Evict only the remaining cold entries. Hits outside observation require no recency bookkeeping.

For a fixed cycle of M distinct keys split into alternating disjoint parts, starting empty without edits, M at most 2C, every resident recurs within the observation window. After the first cycle, exactly max(0, M - C) source keys are missing per cycle. The checks exercise this property. A narrow new working set can wait many frames for admission. Longer periods can evict useful entries and broad changes can erase most reuse.

## Costs

Setup copies F fields. For N positions, expected hash work is proportional to N, replacements and detached links, plus score and post work on misses and one recording step per read on admitted watched misses. Observation setup or cleanup can add O(C) in one frame, charged to accumulated spills. Ranking adds O(N) for one winner, O(N log k) for heap selection or O(N log N) for sorting. Integer sizes and hash collisions affect these costs.

With D subscriptions, persistent live storage is O(F + C + D), with D at most FC. Subscriber sets may retain allocations for past peaks up to O(FC). Temporary storage adds O(N) for gathering, spills and ranking, plus a read list of at most F fields. Capacity zero discards both tables every frame. Cheap callbacks and mostly unique inputs can make gathering and bookkeeping cost more than a direct pass.
