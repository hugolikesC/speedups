# Sampling before grouping two maps

Up to two rows use direct calls. A verified constant input needs one answer. Other batches below 64 rows use nested maps.

Larger jobs sample adjacent and spaced raw keys, then check a prefix of prepared keys. Each stage attempts grouping if at least a quarter of its sample repeats. The full distinct count must confirm that threshold before the table is filled. Dictionary lookup restores every position. Several different labels can share one prepared category and one expensive formatting call.

Preparation runs once per selected row. For more than 512 rows, the prefix rejoins the remaining iterator, so a diverse sample can avoid storing all prepared keys.

A misleading prefix can trigger extra work. If the first 256 prepared keys match and the next 100,000 are distinct, even a trivial finish pays for materialization and a discarded dictionary.
