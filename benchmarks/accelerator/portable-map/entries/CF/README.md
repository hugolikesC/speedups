# A first batch with a fresh prefix and repeated regions

Small requests go straight to the built-in map. Starting at 64 items, a type check must establish that every item has the same exact built-in type of integer, string or bytes before any values are compared or hashed. Other inputs take the direct path and get one callback per position. A constant eligible tuple needs just one evaluation.

For longer eligible requests, each block of at most 1024 positions gets a fresh chance to start reuse. The detector samples adjacent pairs spaced across the block. Three or more duplicate positions in that sample trigger a dictionary of the block's distinct values in first-occurrence order. An initial stretch of unpromising blocks waits until the first promising block is found. This allows an entirely fresh batch to use one direct map. Any waiting prefix runs before the first dictionary evaluation.

A block starting with a known value first tries to gather every answer from the current table. A missing key discards the partial gather before normal processing resumes. This attempt makes no callback calls. New dictionary entries are computed once in encounter order. Full value equality resolves collisions, and membership checks preserve results such as False and None. Direct maps check the number of outputs because a callback raising StopIteration can otherwise silently end iteration. Both paths report that error as RuntimeError.

The table belongs to one call. Before admitting a block the algorithm clears a table holding over 3072 keys, leaving room for the entire block within 4096 entries. Other scratch storage is bounded by the block size. Mixed jobs assemble a list of output references before creating the final tuple.

Long repeated stretches can avoid callbacks even after many unrelated keys. A regular sampling stride can miss repetitions, and an unrepresentative sample can cause unnecessary hashing. Mostly new values, very cheap callbacks or frequent table resets can favor a direct map.
