# Bulk gathering with two levels of dependency tracking

Call `make(score, post, initial, k, capacity)` once and pass each complete tuple of keys and dictionary of replacements to `apply(items, changes)`. The stream copies the initial fields. Each reply is an immutable tuple of final values or winning positions. No future frame is needed.

## Work on each frame

The source dictionary maps keys straight to final values. For two or more positions, `itemgetter` gathers those values in input order, including duplicates. Only a miss enters a Python method to call the scorer and store a result. A second dictionary applies the same rule to the raw inputs of the post function. Multiple source keys can therefore share a transformation. Neither callback runs more than once per distinct input in a frame.

A cold batch without individual dependencies deduplicates with `dict.fromkeys` and uses built-in map loops. If every position is unique, the resulting tuple already has the right order. In a warm table, misses at the beginning, middle and end of a sufficiently large request can trigger a bulk fill. The actual set difference selects the missing keys. Poor probes can change the work, never the reply.

Watched calculations start by recording each reader key in a set for each field it reads. Changing a field removes that set and invalidates its keys. Other sets can still contain those keys after a branch changes. Such an edge can only invalidate an extra result, and each visit consumes the edge until another read registers it. The first changed value on any previously executed read path would invalidate that key. Consequently an entry that survives sees the same replies and follows the same branches.

When a nontrivial replacement batch covers at least half the fields and has at least four entries, the engine clears the source table and passes a bound dictionary lookup directly to the scorer. Every new entry then depends conservatively on the entire field snapshot. The same switch can occur without field edits when at least 16 distinct keys are missing and those misses cover at least three quarters of the requested distinct keys. Existing hits remain valid under this broader dependency. The next effective field edit drops the entire table, resuming individual tracking for a small edit. The post table remains valid throughout.

A repeat of a retained request with no invalidation returns its saved reply. Equal final value tuples also permit reusing a ranking after invalidation or reordering. For one winner the first maximum wins. Other ranks use stable descending sorting, or a bounded heap for a small prefix of a large frame. Positions enter in ascending order, preserving ties.

## Cost and limits

For n positions the gather takes expected linear work, plus scoring misses, recorded reads and post misses. A bulk probe scans the old table only when its size is at most 4n. Exact repeated tuples can still cost a linear equality check. Sorting costs O(n log n), the heap O(n log k), and finding one maximum O(n). These bounds assume ordinary dictionary hashing and exclude the costs of arbitrary precision arithmetic and callbacks.

For F fields and capacity C, persistent storage is O(F + C + E) references. E counts reverse edges and is at most F times C. Invalidated keys still named by old edges count against the same source limit. On overflow the stream keeps the last C positions of the current batch and intersects every reader set with the surviving keys. This can cost a pass over all edges. Overflow of the post table retains roughly half a table of recent insertions. Repeated suffix keys can waste capacity. Capacity zero uses only frame-local reuse. Temporary indexes can cover the entire frame and its dependencies.

The transferable choice is to vary dependency precision while keeping the same gather operation. A production loop can pass a direct read function through a rewrite phase, then pay one full reset to recover selective invalidation. The thresholds here are heuristics. Frequent alternation, many irrelevant replacements, a large reverse index or very cheap callbacks can make this strategy costly.

Run `python3 -B check.py` for hand calculations and reproducible comparisons with direct evaluation, including a rewrite phase followed by sparse edits and exact repeats.
