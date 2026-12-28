# Ordered mapping with a fresh decision in each block

Short tuples go straight through the built-in map. Before any key comparison or hashing, the reuse path checks every input type by identity. Only a tuple entirely of plain integers, entirely of plain strings or entirely of plain bytes qualifies. Other inputs get one callback per position in order.

A job of up to 4096 items fits in a single block. Larger jobs use blocks of 2048. Each block gets its own decision so a long stretch of new keys at the start cannot disable reuse for the remainder.

* A constant block needs one value. A block covered by the current lookup needs only ordered reads.
* For a large block, sample both ends and every sixteenth position between them. The consecutive ends can expose periodic repeats missed by the stride alone. A sample of entirely new, distinct keys sends the block to direct mapping.
* Otherwise collect keys in insertion order and remove known keys from the work list. If seven eighths or more of the positions still need a call, map directly. Otherwise pair each missing key with its result using zip and map. Mapping dictionary lookup over the original block restores every occurrence in order.

Sampling never calls the function. Dictionary equality resolves hash collisions. Missing keys reach the callback in first occurrence order. A failed attempt to read a complete block from the lookup runs no callbacks. Direct mapping and eviction can cause later occurrences to be evaluated again. The code checks the length of every callback map or its resulting dictionary because a callback raising StopIteration can silently end iteration. A short result raises RuntimeError.

The lookup is local to one call and clears before admitting a block that could exceed 4096 distinct keys. Temporary storage is bounded by block size, apart from the output and its assembly. Expected work is linear with ordinary hash costs. Mostly new keys can make the type check and sampling pure overhead. Repeats confined to unsampled positions can go undetected, and even a small amount of reuse may be valuable when callbacks are expensive.
