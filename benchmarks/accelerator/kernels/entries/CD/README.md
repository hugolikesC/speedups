# Reuse a ranked prefix across moving windows

The stream returns the final values in input order or the first k positions by descending final value, breaking ties by increasing position. All four combinations of watched or plain scores and ordered or ranked replies use the same source table. The instance only sees the current frame and its own bounded state.

## Exact shortcuts

A dictionary hit supplies the final integer. On a miss, the loop scores the key once and checks a second dictionary keyed by the raw score before calling the projection. A watched miss records the distinct fields actually read, with a set of readers for each field. Effective replacements remove every affected entry from all its reader sets before evaluation. For any surviving entry, induction over the old reads gives the same replies, hence the same branches, next reads and result. Invalidation also discards the saved frame. All keys of a saved frame must remain resident.

An equal frame can return the saved answer. Otherwise the loop probes for a translated interval covering at least half the new frame. It tests offsets up to 64 in either direction and verifies the entire proposed overlap by tuple equality. Ordered output copies that slice and evaluates its fringes.

For small k the ranked loop can save up to eight extra winners. Suppose s positions from the saved sorted prefix survive in the overlap. Every omitted overlap position still follows all s, since the scores are unchanged and translation preserves relative order. If s is at least k, stably sort the new left fringe, translated survivors and right fringe together and retain only the first s. Equal survivors are already in position order. This proves the retained prefix valid again for the next shift. If too few survive, rank the whole window. This bounded certificate can transfer to any runtime with exact overlap and unchanged scores on that interval.

A separate probe tries up to three candidate periods of length at most 32. Equality of the two full offset slices certifies every repetition, including a partial last cycle. Evaluate one cycle and repeat its values, or sort its offsets by value. For each tied group emit positions in cycle order, then offset order within each cycle. Stop at k. Missed shifts and periods only forgo work savings.

## Cache pressure

A short sweep can evict every recurring key from a FIFO cache. At compaction, a byte array records recent integer hash buckets for new admissions since the last compaction and older entries requested now. A second observation can protect a resident key. Protection covers at most half the slots rounded up. Marks age after batches of 8 times capacity plus 32 observations. Bucket collisions only influence eviction. Lookups always compare exact keys. A verified sliding window takes priority when it fits. Small shifts can retire outgoing keys directly after checking that no duplicates remain.

The check alternates three recurring keys with 80 fresh keys six times at capacity 32. The three-key frames have 6 misses in 18 requests against 18 for FIFO, counted from cache membership at frame entry. Both have to score all 480 fresh keys. This example uses disjoint bucket ranges. Longer gaps, aliases or a changing working set can defeat protection.

## Costs and limits

For n positions the ordinary path uses expected linear dictionary work plus callback costs. Full ranking uses a stable sort or a heap for a short prefix. A verified shift still costs linear comparison and temporary slicing, but only s survivors and the new fringes enter the reduced sort. Periodic ranking costs linear verification plus sorting one period and emitting k positions. Probes, tracing and compaction can outweigh cheap callbacks.

For capacity c and f fields, persistent state has O(c + f + d) live references, where d counts resident key and field dependencies. Reader sets can retain spare space after deletion, with up to O(c times f) slots overall. The bucket array uses 64c + 257 bytes once allocated. A frame can add up to n temporary keys and their dependencies. Invalidation visits changed reader sets and removes incident edges. Compaction can scan the tables, fields and dependencies. These estimates assume ordinary integer and dictionary costs. Large integers and concentrated hashes can increase them. Zero capacity clears both tables after each frame.

The checks compare complete answers to fresh evaluation and independently sorted positions. They cover changing branches, duplicate and tied positions, short periods, imperfect repetitions, slides, capacity pressure, empty frames, large integers and preservation of inputs and old replies.
