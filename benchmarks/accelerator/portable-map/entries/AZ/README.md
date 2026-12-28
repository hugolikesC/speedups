# Bounded reuse within one batch

The mapper calls the function directly on short tuples. Before comparing or hashing any input, it checks that the entire tuple shares one exact built-in type among int, str and bytes. A mismatch anywhere sends the whole tuple through direct mapping. Even a final subclass or boolean prevents reuse, and the type checks use identity so custom equality never runs.

An eligible constant tuple needs one answer. For up to 1024 items, the mapper checks whether the last key repeats. If so, a dictionary preserves first occurrence order for evaluation and supplies every result in input order. Otherwise it maps directly.

For longer inputs, each block of up to 1024 items gets a new chance to start reuse. A repeated last key starts a least recently used cache. The cache holds at most 4096 keys and carries results across block boundaries. If fewer than a quarter of a block's calls hit, the mapper clears the cache and resumes checking for repetition. This lets a repetitive region benefit after a distinct prefix and releases past keys when the input changes.

Sampling only selects a route. Actual hits require equal values, and eviction only causes a later recomputation. The function must be deterministic with immutable results. A callback raising StopIteration can end a Python map early, so every mapped segment is checked for its expected length before processing continues. A short result raises RuntimeError.

The type pass and probes cost work even on distinct inputs. Long common prefixes can make comparisons expensive. A unique last key may hide duplicates, a repeated one may trigger needless setup, and a cycle larger than the cache can cause repeated misses. Cheap functions may favor direct mapping. Beyond the output list and final tuple, storage is bounded by the cache and temporary block data. Entry limits do not bound the byte size of individual values.
