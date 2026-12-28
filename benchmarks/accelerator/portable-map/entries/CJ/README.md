# Share repeated values within a single map

Short tuples go straight to map. From 64 items onward the first type must be exactly int, str or bytes to permit sharing. A second map compares every type to that first type by identity. Any mismatch takes the direct path before any sampling. Even a final boolean in a tuple of integers rules out sharing. This check never compares or hashes input objects.

For eligible inputs the planner looks for repetition in blocks of 2048 positions. It samples the first and last 16 positions and every sixteenth position in between. A block shorter than 32 skips sampling. If at least a tenth of the sample repeats earlier sample values, that block uses a local cache. Sampling makes no callback calls. If every sample misses the threshold, the entire job uses one direct map without a lookup table.

Once a block qualifies, the planner uses a single cache for qualifying blocks. Other blocks bypass it, so a stretch of new keys cannot evict earlier popular values. Hits skip only equal inputs. Both paths process positions in order, and a later miss may recompute an evicted key. Cache entries can hold any immutable output, including None and False. Each mapped tuple must match its input length. A shorter one means the callback raised StopIteration, so the operation raises RuntimeError before another block runs.

The cache holds at most 4096 keys and lasts for one call. A job of at most 4096 positions needs no eviction policy. Longer jobs evict the least recently used key. Apart from the final output, temporary storage covers a bounded sample and block slices and results. Standard iterators handle the per-position loops.

This can save work when costly repeated inputs appear after a unique prefix. The type scan and sampling cost extra work on mostly new inputs. A regular stride can miss runs or overstate repetition. Frequent eviction, expensive key hashing or a cheap callback can also favor a direct map. The sample thresholds affect only the decision to share.
