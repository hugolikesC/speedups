# Mapping repeated values in blocks

The batch starts with a type check before any keys are compared or hashed. Every item must have exactly the same built-in type, either bytes, str or int. Mixed inputs and subclasses take the ordinary map path, which calls the function at every position. Short tuples go straight to that path without a type check.

The processor works in blocks of up to 2,048 positions. With an empty cache it samples adjacent pairs throughout each large block. If the sample contains no repeats, it maps that block directly. A run of unique values at the beginning therefore leaves later blocks free to take a different path. Sampling calls no user function.

For a warm cache, itemgetter can return a complete tuple of hits in input order. On a miss an insertion-ordered dictionary records each distinct key once. The filterfalse iterator drops keys already cached. Map and zip fill the missing entries in first-occurrence order. The same gather then restores duplicates and order. A single trailing position gets separate handling because itemgetter would return a scalar.

The lookup holds at most 4,096 keys. If the new entries would exceed that limit, only cached keys in the current block survive before insertion. An entirely new block of distinct values clears the cache. Evicted keys can be computed again on later occurrences. Temporary indexes are bounded by block size. The block replies and final tuple use space linear in the number of positions. All state belongs to the current call.

A callback that raises StopIteration can silently shorten a map. The direct path checks the output length and the cache path checks the number of inserted entries. Both raise RuntimeError on a short result. A failed lookup catches KeyError only around dictionary reads, leaving callback exceptions visible.

Repeated byte labels can share conversions even when they come from separate objects. Cheap functions, mostly unique data, collisions and patterns missed by the sample can make the checks and dictionary work cost more than a simple map. A small recurring set mixed with occasional new keys still requires rebuilding the distinct list for each partially cached block.
