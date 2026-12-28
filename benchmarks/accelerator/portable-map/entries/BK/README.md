# Mapping a batch that changes from distinct to repeated keys

A feed can begin with unique records and later repeat the same few byte strings. This map decides again at each page. It keeps no state between calls.

Short batches use the ordinary map. For longer batches a type check covers the entire tuple before any key comparison or lookup. Only an exact common type of bytes, str or int enables reuse. All other inputs go through the original callback once per position in order. Uniform batches need one result, repeated to the requested length.

## Pages and lookup

Up to 4096 entries fit in a single page. Larger jobs use pages of 2048 positions. Equal consecutive pages can copy their preceding answers. Otherwise a page already covered by the table can gather its answers directly. A failed gather has called no user function.

A dictionary enumerates the remaining distinct keys in first appearance order. Each missing key gets one calculation. Gathering by the original keys restores every occurrence, including separate byte objects with equal contents. Python dictionary equality resolves hash collisions. A stored answer can be None or False.

If every position was a distinct miss, the computed tuple already has the requested order. The map keeps those answers beside the ordered keys and postpones filling in the dictionary. A disjoint next page drops those keys. An overlapping page first pairs the saved keys with the earlier answers. This keeps a long run of new values from filling a larger table.

When adding a full page might exceed 4096 keys, the map retains only entries used by that page before admitting misses. The retained entries and new keys then belong to the same page. An evicted value may be calculated again at a later occurrence.

## Costs and limits

The result uses linear space, with a temporary output list on large jobs. The lookup never exceeds 4096 distinct keys. Page slices, ordered keys and intermediate results also use bounded storage in entries. Key and answer sizes matter, especially for long byte records.

Type checks, hashing and gathers can dominate cheap callbacks. A late lookup miss can repeat most of a gather. Widely separated repetitions can fall outside the retained set, and many colliding integers can make dictionary operations expensive.

Every callback map checks its result length against its input count. A callback raising StopIteration would otherwise silently truncate the result. A short result raises RuntimeError. Other callback errors propagate directly.
