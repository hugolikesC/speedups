# Reusing map results across adjacent blocks

Short tuples go straight to the callback. Before doing any key comparison
or hashing on longer inputs, the mapper checks that every item has the same
exact built-in type among int, str and bytes. It compares types by identity.
A mixed tuple, a subclass or any other type takes the direct path in order,
even if only the last item rules out reuse.

A constant input needs one answer. Otherwise the mapper handles up to
2,048 positions at a time. Equal adjacent blocks can share the previous
result tuple. For a changed block, a familiar endpoint suggests trying the
previous dictionary. The mapper can also discover repetition at either end
of a block after a stretch of unique values. For blocks starting with a
single byte, the wider sample can cover more than the 256 possible one-byte
values. All lookups still use complete keys, including longer byte strings.

When at least half the distinct sampled keys recur from a preceding direct
block, its inputs and completed answers can seed a dictionary on demand.
A successful gather returns values in position order. A missing key stops
the gather before any callback runs. The mapper then builds an ordered
dictionary from the new block, carries over shared answers and computes
missing values in first-occurrence order. A stored False or None is a
valid answer. The direct path checks its result length because map can
silently stop if a callback raises StopIteration.

At most two dictionaries of 2,048 keys coexist during replacement. The
remaining scratch space is bounded by the block size apart from assembling
the ordered output. A prefix and suffix can miss repetition in the middle,
or suggest reuse for a mostly unique block. Cheap callbacks, frequent
changes of working set and costly key comparisons can make a direct map
preferable. Values that fall out of the dictionary may be recomputed on
a later occurrence.
