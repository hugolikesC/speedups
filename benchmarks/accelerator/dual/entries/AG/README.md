# Choosing where to reuse work in an ordered two-stage map

A print shop lays out 12 stickers per sheet and packs sheets in tens. Orders for 121 and 129 stickers both need 11 sheets. The first calculation rounds the sticker count up to sheets. The second returns one pack and one loose sheet for either order. Reusing the second answer can help even if every order quantity is distinct.

## Decision within one call

The mapper handles fewer than 16 items with two nested maps. For larger batches it checks both levels of reuse while producing the first few answers of a block. This prefix uses up to 32 actual positions. Every answer it produces stays in the result.

A block with no observed hits sends the rest through nested maps, avoiding further dictionary work there. The next block doubles in size up to 2,048 positions, so long stretches of new values get fewer checks. Later prefixes can still discover a change in repetition.

An input hit saves two calls and an intermediate hit saves one. The mapper uses these counts to choose the first lookup for the rest of the block. When intermediate hits dominate, a lazy map feeds prepared values straight to the lookup loop. When input hits dominate, a miss can also consult the second table if it helped in the prefix. After either choice the next block has 512 positions at most.

## Correctness and costs

Each dictionary maps keys of one exact type to final answers. Only plain integers, text or bytes qualify. The hot path checks the exact type before membership, keeping text and bytes apart. Other types bypass that table. A table can release its type after a prefix with no compatible keys. Membership works independently of the stored result, including false values and unhashable objects.

Each position is resolved before the next preparation. Callback errors propagate without a dictionary exception handler. A callback raising StopIteration can silently shorten a map, so each block checks its output length. Explicit and swallowed cases both produce RuntimeError.

Each table is cleared before a block could push it past 4,096 entries. Apart from the output, temporary slices are bounded by the block size. Type checks and prefix lookups can outweigh cheap callbacks. An unrepresentative prefix can miss repeats or select an unhelpful table. The choice counts calls and cannot infer their relative expense.
