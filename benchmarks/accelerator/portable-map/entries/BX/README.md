# Carry map results across uneven bursts

The operation returns a tuple in input order. It assumes a pure deterministic
callback with immutable answers. Every call starts empty.

For fewer than 64 positions the implementation maps directly. Before any
input comparison or hashing on larger jobs, it checks the exact type of
every item required to establish homogeneity. Only all-int, all-str or
all-bytes tuples qualify. Every other tuple gets one call per position in
order. The type test uses identity, including for classes with custom
equality.

## Moving from fresh to repeated keys

Without an active lookup, a block of up to 512 positions is sampled at its
head and at intervals through the rest. A sample with no duplicates or
overlap with the preceding direct block's sample leads to ordinary mapping.
The next block gets its own decision. Overlap lets the current block build
an index from the preceding inputs and already produced answers.

During reuse, dictionary reads append results until a miss. The length of
the completed output gives the next starting position. This lets a new
block begin partway through the old one when a burst ends. A uniform block
can repeat one answer after an exact count. For other misses, an ordered
dictionary collects the block's distinct keys. Filtering out known keys
preserves first occurrence order. New values are computed once and gathered
back in the original order, including duplicates.

Sampling changes only the amount of work. Every hit uses exact dictionary
equality. Presence is independent of the result, so false values and None
work. The miss handler surrounds only dictionary reads. Callback errors
propagate, and a short callback map indicates StopIteration and raises
RuntimeError.

## Costs and limits

A block with new keys at more than three quarters of its positions retires
the lookup. Above 3584 entries the index keeps only the current block before
processing more items. A block adds at most 512 keys, keeping the lookup
within 4096. Scratch space is bounded by the block size plus the output
list and its final tuple.

Repetitive stretches can reuse answers across many blocks. A sample can
miss a pattern or give a misleading impression of repetition. Evicted keys
can recur. Scanning types, slicing blocks and managing lookups can outweigh
the saved work for inexpensive callbacks or mostly distinct inputs.
