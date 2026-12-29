# Reuse before and after preparation

Repeated inputs can save both calls. Distinct inputs that prepare to the same key can share a large immutable result.

Short batches use nested maps. Each longer batch checks for repetition at both stages. For large collections, a sample from both ends and a stride through the middle can skip indexing. Matching shifted slices prove a period, including any partial copy. Otherwise a dictionary groups keys when at least a quarter of the positions are duplicates. Restoring positions in reverse stage order preserves every answer.

Expected work outside the callbacks and auxiliary space are linear in the batch length for fixed-size values. Consider 64 distinct keys, 448 adjacent pairs and 64 more distinct keys. The stride of 32 misses every second occurrence. Both stages can repeat expensive work while still paying for the intermediate tuple.
