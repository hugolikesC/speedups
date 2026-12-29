# Sharing results by output position

Consider bin labels such as `bin3/blue`, `bin7/ochre` and `bin5/blue`. The first function extracts the shade. The second converts it to a display name. The third record can reuse the first display name even though its bin differs. A repeated complete label can skip both functions.

## Lookup and ordering

Each stage has a slot for its most recent eligible key and a dictionary for other repeats. Both store an index into the output. A slot hit requires the same exact type and equal value. The dictionary uses normal key equality to resolve hash collisions. On a miss, the current position becomes the index for that key. The loop resolves its answer before starting the next item. If a callback fails, the whole call exits, so an unfinished position can never supply a hit.

Each dictionary holds one exact built-in type at a time. Switching among int, str and bytes clears that stage, preventing cross-type comparisons. Other types bypass the corresponding lookup. No answer is hashed, tested for truth or compared with a sentinel. A callback KeyError propagates. Explicit loops translate StopIteration into RuntimeError, and paths using map check for premature exhaustion before proceeding.

## When to skip a lookup

Fewer than 16 items go straight through nested maps. Larger jobs begin with both lookups on up to 32 actual positions. Each stage counts hits among the positions reaching it. If only one of the two saves at least one call per eight opportunities, the next block of up to 512 positions uses that stage alone. If no active lookup qualifies, a direct stretch starts at 64 positions and doubles after consecutive blocks with low hit rates, up to 1,024. Both lookups resume after a direct stretch or a successful single-stage block. All decisions use required results. No item is evaluated as a trial.

A stage clears its dictionary before a block that might exceed 4,096 entries. Besides the output, storage is bounded by these two tables and a short slice of the input. Large keys still occupy their full size. Cheap callbacks, frequent type switches and many distinct values can cost more with tracking. A run of repeats can begin during a direct stretch, and a capacity reset can discard useful results.
