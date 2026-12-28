# Bounded reuse for a changing batch

`run(function, items)` takes a pure unary function and a tuple. It returns
an ordered tuple of immutable results. For example, a run of distinct box
codes may give way to thousands of scans of a few common codes, then back
to individual orders.

Batches shorter than 64 go straight to `map`. For longer batches, an
identity check on each input's type must establish a single exact type
of `int`, `str` or `bytes` before any key comparison or hashing. All other
batches call the function once per position in order. A constant batch
can repeat a single answer after checking every position.

The first block holds up to 512 items. With an empty cache, blocks of at
least 256 items get a cheap check of both ends and every eighth interior
position. A sample with no repeats sends that block straight to `map`.
Otherwise an ordered dictionary collects the distinct keys still missing.
If at least one eighth of positions can reuse results, the function runs
once per missing key in first-occurrence order. Dictionary lookups then
reconstruct the block, including any `None` and `False` results.

Direct blocks discard the cache and double the next block size up to
4,096. After reuse, lookup alone can handle long stretches of known keys.
A miss resumes the decision at the first unanswered position with a
512-item block. Only the lookup catches `KeyError`. A callback raising
`StopIteration` causes `RuntimeError`, detected by checking output length
when `map` would otherwise stop early.

The cache is local to one call. Before collecting keys, the algorithm
clears it if adding the whole block could exceed 4,096 distinct keys.
Samples and temporary dictionaries are bounded by block size. The output
list and final tuple require linear space.

Repeated expensive work can justify the type scan and lookups. Cheap
functions and mostly distinct batches can lose to direct mapping. Sparse
sampling may miss a repeating pattern, and conservative resets can evict
useful results. These decisions affect work only. Run
`python3 -B -bb check.py` for the deterministic checks.
