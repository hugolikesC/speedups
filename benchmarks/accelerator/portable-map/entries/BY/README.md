# First-batch mapping with uneven runs

The callback must be pure and deterministic and its results immutable.
Short inputs use a direct map. Before any input comparison or hashing on
a longer job, an iterator checks the identity of every exact type against
the first one. Only plain integers, strings or bytes of a single type
qualify for reuse. A mismatch selects direct mapping for the entire tuple,
including the prefix. The check uses identity on types so even a custom
metaclass cannot intercept an equality test.

A uniform tuple needs one result. Otherwise, each block of up to 1024
positions gets a fresh decision. A block equal to the preceding block can
copy its reply. For other blocks, pairs of neighboring positions sampled
across the block give a local indication of repetition. Sampling never
calls the callback. A region of distinct values can therefore give way to
runs later in the same job, and the next region can return to direct mapping.

Repeated samples select a bounded local cache. If both ends of the block
contain long runs, groupby takes each consecutive equal group in order.
The group length controls how many copies of the result to emit, so the
runs can have different lengths. Other repetitive blocks use a cached map.
The samples only select a method. Actual reuse requires equal keys, equal
consecutive values or equal complete blocks. First encounters are evaluated
in input order. A key can be evaluated again after eviction or in a direct
region. A short map result signals callback StopIteration and raises
RuntimeError. Direct calls inside the grouping and uniform paths convert
that exception explicitly.

The cache holds at most 3072 keys for this job. One preceding block adds
at most 1024 positions. Samples, group materialization and copies use
bounded block storage. The output list and final tuple can coexist.
Expensive callbacks on repeated values may benefit. Cheap callbacks can
favor direct mapping because of the type scan and sampling. Strided
samples can miss repetitions, repeated ends can surround a changing
middle, and a working set larger than the cache can evict useful entries.
