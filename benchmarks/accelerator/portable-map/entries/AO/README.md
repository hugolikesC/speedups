# Reuse within a changing batch

A short request goes straight through Python's map. For a longer request, the first pass checks the exact type of every item before comparing or hashing any keys. Only a tuple consisting entirely of plain integers, plain strings or plain bytes of one type can enter the reuse path. Other inputs get one callback per position in order.

## Local decisions

The implementation processes up to 1024 positions at a time. Two equal consecutive blocks can share a complete reply. Within a new block it first tries a dictionary gather if the first key is known. A failed gather has called no callbacks. It also checks for a short cycle by finding the next occurrence of the first key and comparing the complete overlapping slices. Equality proves that every later position equals the one a cycle earlier, including a partial last cycle.

Otherwise, pairs of adjacent positions sampled across the block check for repeats or earlier dictionary entries. An apparently distinct block goes straight through map and leaves the dictionary intact. A promising block gets a count of distinct missing keys. If more than three quarters of its positions would need calls, it also takes the direct path. This decision starts afresh for every block, so an initial stretch of unique inputs does not disable reuse later.

On the dictionary path, insertion order gives the missing keys in first-occurrence order. A complete lookup restores the requested order and multiplicity, including results such as None and False. The sample never supplies answers. Every callback runs on a requested key. A short map result from a callback raising StopIteration becomes a RuntimeError. Other callback exceptions propagate.

## Storage and tradeoffs

At most 3072 keys reside in the dictionary. Before an insertion would overflow it, only entries needed in the current block survive. The previous block accounts for at most another 1024 keys. All state is local to the call. Temporary slices and lookups are bounded by block size. Accumulating and returning the output takes linear space.

The type pass, pattern checks and result copying can outweigh savings for cheap callbacks. Sampling can miss dispersed repeats. A cycle whose first key occurs twice inside it can defeat the period guess. A mostly successful dictionary gather can also fail late and require another pass. None of these choices changes the output.
