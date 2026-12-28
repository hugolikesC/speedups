# Detecting repetition as a batch changes

Short inputs go straight through map. Before any key comparison or hashing,
the other path checks that every element has the same exact built-in type,
either str, bytes or int. All other inputs get one callback per position in
order. Each map checks its result length because a callback raising
StopIteration can otherwise silently end the iteration.

Each block of up to 2048 items gets its own decision. A successful lookup
of the entire block supplies all results immediately. Otherwise a sample
includes 32 items from each end and every 32nd position. This catches a
periodic block whenever its length exceeds the period by at least 32.
For period p, some position r among the first 32 has r + p divisible by
32. Both positions are sampled and their keys agree.

An apparently new block goes through map directly. If its sample overlaps
the previous block's first 32 keys, the mapper can instead index that
previous block from the inputs and already computed outputs. This defers
building a dictionary for a list of distinct keys until some return.

When there is evidence of repetition, an ordered dictionary identifies
the first occurrence of each missing key. If more than seven eighths of
positions would still require calls, the mapper evaluates the block
directly. Otherwise it calls only the missing keys in first-occurrence
order and gathers every position. Only exact dictionary lookups authorize
reuse. Samples may miss irregular repeats or suggest an unnecessary index.
A partial lookup never calls the function, so retrying cannot duplicate
work at a position.

The lookup holds at most 4096 distinct keys for one invocation. Before
an insertion would exceed that limit it keeps only current hits. Rebuilding
from a previous block first clears the lookup. Other temporary key storage
is bounded by the block size. Output storage is linear in input length.
The type pass, slicing and sample checks can outweigh savings with cheap
functions or mostly new keys. Widely spaced repeats may be evicted, and
hash collisions can make dictionary operations expensive.
