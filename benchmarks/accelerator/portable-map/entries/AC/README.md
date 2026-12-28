# Direct calls for small jobs and local reuse for repeated keys

The mapper handles zero, one or two items directly. Below 128 items it skips all key inspection. Larger jobs qualify for reuse only after every item passes the same exact type check for integers, strings or bytes. Any other job runs in input order without hashing or comparing keys. The direct map checks the output length because a callback raising StopIteration can otherwise look like normal exhaustion. The mapper reports that error as RuntimeError.

Eligible jobs use blocks of up to 1024 positions. An exact repeat of the previous block can reuse its whole answer. Within a block, equal halves can be folded repeatedly. The shorter sequence has the same first occurrences in the same order. A dictionary records those keys in insertion order.

If more than half the original positions are distinct, the mapper calls the function directly on the block. Otherwise it fills missing entries in first-occurrence order, gathers results for the shorter sequence and repeats them to restore every position. Each block makes its own decision, so unique keys at the beginning cannot disable reuse later.

Integers from -512 through 511 fit in a 1024-slot list. Python's negative indexing puts the negative keys in the upper half and nonnegative keys in the lower half. A private marker distinguishes unused slots from valid results such as None and False. Other blocks can use a dictionary cleared before a batch could exceed 1024 entries. Both tables are local to one call. Together with the previous and current blocks they cover at most 4096 distinct keys. Output storage grows with the input length.

The type check, block copies and dictionary construction can cost more than cheap calls on mostly unique inputs. Long strings can also make equality checks expensive. Sparse table resets and shifts in the repeating pattern can force extra evaluations.
