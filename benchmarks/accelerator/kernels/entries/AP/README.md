# Sharing postprocessing across different source keys

A stream keeps projected values by source key. A second table can reuse the result of `post` when different keys yield the same raw score. An almost injective scorer makes inserting every raw score expensive. The stream samples this second table in blocks, counting only scores it actually computes. A thousand duplicate rows satisfied by the source table contribute no evidence of reuse at the second stage.

## Choosing where to cache

The first 16 computed scores use a least recently used cache keyed by the exact raw integer. If at least one in eight lookups hits, double the next window up to 256. Otherwise call `post` directly for 49 evaluations and try another 16. Success resets the gap. Consecutive failed probes increase it to 113 and then 241. The cache survives each gap. Two aligned iterators feed keys and scores to a dictionary update, so each block makes one choice between cached and direct calls.

On a continuous stream of distinct scores this settles at 16 lookups per 257 evaluations. Each direct interval is bounded, although a short burst of repetition can fall entirely inside one. The check exercises 708 distinct scores across uneven frames, then 752 new keys sharing one score. It verifies 64 cache misses in the first phase and one miss plus 751 hits in the second. These count second-stage lookups only. The hit threshold is a heuristic. Cheap projections, long reuse distances or periodic input can make it a poor choice.

## Freshness and ranking

For each retained source key, record its distinct field reads and index those edges in reverse. An actual replacement drops every dependent key and all its edges. Unused fields still receive their new values. A surviving key sees the same replies along its previous deterministic path, including all routing decisions. Recomputed keys acquire new edges even if projection hides a change. Raw scores need no field invalidation because `post` depends only on that integer.

On overflow, keep current hits and admit new keys in first occurrence order up to capacity. Extra keys share results within the frame without tracking reads. A frame fitting in capacity can reuse its immutable reply on identical ordered input. When edits intersect the cache, build a membership set lazily and refresh the affected frame keys. If their projected values stay equal, the previous answer remains valid. Otherwise expand in position order and rank again if requested. The first maximum, stable heap selection and stable descending sort all favor earlier positions at ties.

## Cost and transfer

For n positions and c replacements, ordinary mapping takes expected O(n + c) table work plus callbacks, read tracking and removal of affected edges. Overflow can scan the entire source cache and remove its inactive edges. Tuple comparison and membership construction can each cost O(n). Ranking adds O(n) for one winner, O(n log k) for small k or O(n log n) for sorting. These bounds use ordinary hashing and unit integer costs. Large integers and collisions can cost more.

With capacity C and F fields, persistent storage includes F current values, up to C source keys, at most min(C, 2³⁰) post entries, one frame of at most C positions and up to C × F dependency edges. Temporary storage can additionally cover the current frame and discarded keys. At zero capacity only field values survive as data. Broad edits and constantly changing working sets can waste tracking work.

A runtime can adopt the block policy independently. Measure hits at each pure transformation on the actual upstream misses. Keep dependency repair separate from output comparison so an unchanged category can suppress ranking while future routing remains correct.
