# Build position indexes after visible score changes

Each instance caches the final value by source key and separately caches post by raw score. A watched calculation records its key in each field's reader set. Replacing a field consumes that set. Once all replacements are installed, affected keys are invalidated and evaluated on demand. A key that switches branches can retain an extra edge to the old branch until that field changes or the key is evicted. This can cause extra work. Every field used by a live result still has an edge, including newly read fields when the final value stays equal.

A new layout uses direct mapping and, for ranking, a stable descending sort or a first maximum for one place. Equal keys share computation while each occurrence has a separate position. Only a layout that fits can retain an answer. On the same layout the processor compares **post outputs** before touching position lists. For example, a score changing from 17 to 19 under a threshold of 20 still refreshes the calculation's dependencies. It earns no credit toward building an index.

## When to build and retire

A ranked reply survives edits whose old and new occurrences all lie behind its last selected position in score order. For equal scores the first occurrence must be later than that position. Without position lists a tie is treated conservatively. This test preserves both the winners and their order.

The first small edit batch that passes these filters pays for a direct answer. A second such batch on the layout builds position lists by key. A large batch interrupts that count. The initial estimate uses changed keys, then the lists give the actual number of moved positions. The heuristic limit is the larger of four and twice the bit length of the frame size for ranking, or the larger of four and one twelfth of the frame size for full output.

Full output patches a copy at every affected position. Ranking keeps ascending positions grouped by final value and visits values in descending order. It remembers the original indexed value of each changed key until repair. Changes below the cutoff can therefore wait, and an undo cancels a pending move. Before reading the index it moves every outstanding occurrence or rebuilds if too many would move.

One large relevant batch freezes the indexes and uses direct evaluation. A second consecutive large relevant batch discards them. A smaller relevant batch ends this grace period. A layout change always discards both indexes. These thresholds are heuristics. A runtime can transfer the decision rule by counting only changes that survive each stage, preserving dependency updates even when downstream work is skipped.

## Costs and limits

For n positions and k winners, direct mapping costs O(n) expected dictionary work plus callback misses. Sorting costs O(n log n) worst case. Unchanged layouts can still cost O(n) to compare. Field edits visit the affected reader sets, including stale edges. If old cache entries may be inactive, the first invalidation can build an O(n) membership set.

Construction costs O(n) expected work plus sorting the distinct final values for ranking. A full patch copies O(n) entries. Repairing p moved positions can cost O(p n) for sorted list shifts, followed by O(k) output work. Frequent bursts, large tie groups, changing layouts or short runs ending at promotion can make direct evaluation preferable. Integer costs depend on bit lengths.

With F fields and capacity C, retained storage is O(F + C + F C) entries including stale readers. Overflow keeps keys from the first C positions and intersects all reader sets with those keys. Post overflow keeps the newest half of capacity by insertion order, rounded up. Temporary storage can include n positions and up to F additional edges per distinct input. Zero capacity keeps only field state between frames. The checks use direct per-position evaluation and an explicit tie order, with separate checks for hidden dependency changes and index retirement.
