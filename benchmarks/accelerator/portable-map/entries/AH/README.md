# Adapting within one batch

An empty input returns immediately. Below 64 positions the mapper calls the function directly in order. For longer batches, every position must have the same exact built-in type, either integer, string or bytes, before any input comparison or hashing. A late Boolean, subclass or other type sends the entire request to direct evaluation. A constant batch of eligible keys can use one result after a full equality check.

## Switching as the input changes

The first block covers up to 512 positions. A sample of at most 64 keys looks for repeats within the block or among saved results. The stride alternates on successive full blocks to reduce alignment with repeating patterns. When the sample looks new, one direct map supplies the block. Only sampled positions and their actual results enter the lookup for later blocks.

On evidence of reuse, an insertion-ordered dictionary identifies missing keys in order of first appearance. Each gets its result from one call. Looking up the original positions restores order and duplicates. If at least a quarter of the block saved a call, the next block tries up to 1024 lookups first. A miss keeps any prefix already appended and evaluates the remaining missing keys. A block with fewer saved calls returns to sampling. This lets a run of new keys give way to repeated work and back again.

A sample controls the choice of method. Reuse itself requires an equal dictionary key, so hash collisions cannot substitute a different answer. The lookup stores values directly, including `False` and `None`. Only dictionary reads are inside the missing-key handler. Each callback map checks its result count because a callback raising StopIteration can otherwise end iteration silently. A short result raises RuntimeError.

## Costs and limits

Before admitting a block, the mapper clears its lookup if even adding every remaining key could exceed 4096 entries. Temporary work is bounded by a block. The growing output list and returned tuple use linear space. With ordinary dictionary costs, work outside the callbacks is linear in the number of positions plus the cost of hashing and comparing the values.

Long repeated regions can avoid many evaluations. A periodic pattern can still escape the samples. A single shared key can prompt indexing of an otherwise new block, and clearing a full lookup can discard useful entries. Cheap callbacks and short stretches of reuse may leave too little work to recover the cost of type checks, sampling and indexing.
