# Reconstructing ordered results in blocks

The mapper takes a pure deterministic function with immutable results.
Batches below 64 positions go straight to a built-in map. For larger
inputs, reuse requires the same exact type at every position, limited
to plain integers, strings or bytes. The check compares type objects
by identity. Even a subclass in the last position disables reuse for
the entire call. The fallback never compares or hashes input values.

## Reuse within a batch

Work proceeds in blocks of at most 1024 positions. A block equal to its
predecessor can copy the preceding output slice. A uniform block can
repeat one result. Otherwise a built-in map looks up known values in
order. The first missing key stops that lookup. The current output length
locates the first position still needing a result.

For the remaining positions, sample at most 128 evenly spaced keys.
If more than seven eighths of the sample are distinct, use a direct map.
Otherwise build a dictionary of distinct keys in first occurrence order.
Evaluate missing keys in that order, then map dictionary lookup over
the original positions. Every duplicate keeps its place. Dictionary
membership works for results such as zero, False and None, and ordinary
dictionary equality resolves hash collisions.

Only the lookup catches a missing key. A callback's own KeyError escapes.
Direct mapping checks the result length because a callback raising
StopIteration can end a map early. Both evaluation paths report such a
failure as RuntimeError. No partial output is returned.

## Costs and limits

The result list and final tuple take linear space. The local result
dictionary holds at most 2048 keys. It is cleared before a group that
could exceed that limit. The temporary dictionary has at most 1024
keys. Only bounded slices and samples are needed alongside the output.
All state expires when the call returns.

Sampling each block lets later repetition matter after a unique prefix.
Regular spacing can miss repeats or exaggerate them. Clearing the
dictionary can cause additional evaluations. Hashing long keys, comparing
nearly equal strings and checking every type can outweigh a cheap
callback. Many hash collisions can also make dictionary operations
expensive. The sample changes the amount of work, never the answer.

Run `python3 -B -bb check.py` for ordered comparisons, type and error
checks, changing workloads and inputs that reject comparison or hashing.
