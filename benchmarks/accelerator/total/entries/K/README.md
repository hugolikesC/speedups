# Caching a repeated finish step

This map assumes total, pure callbacks and one exact key type per stage
chosen from `int`, `str` and `bytes`. Pairs need no table. For 3 to 64 rows,
the map groups raw inputs if the first recurs. A dictionary handles up to
64 prepared values without importing a cache wrapper.

Larger batches sample even and odd positions separately. Repeats can trigger
input grouping or a local `functools.cache` for the finish step. When few
distinct keys appear in the sample, the map preloads their answers. A miss
requires finishing only unseen keys. This can save work when distinct
records share expensive conversions. Temporary storage is at most linear.

Sampling can miss regular patterns. Among 4096 distinct inputs, suppose only
zero-based positions 2, 8, 14 and so on share a prepared key. The sample
visits multiples of 66 and odd positions only. Every finish still runs,
with extra setup.
