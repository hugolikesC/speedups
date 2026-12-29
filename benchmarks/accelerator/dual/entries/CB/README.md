# Share output positions across two calculations

A paper inventory uses records such as 14/matte and 14/linen. The first
step extracts drawer 14. The second converts the zero-based drawer number
to shelf B, position 5, in a cabinet with ten drawers per shelf. Both
records produce B5. A repeated record can skip both steps, while different
records for the same drawer can share the second step.

Each stage keeps separate dictionaries for exact integers, strings and
bytes. On a lookup, setdefault records the current output position if the
key is new. An earlier position means its answer is available in the
output list. This handles a hit and an insertion with the same operation.
It also keeps arbitrary results, including False and None, out of the
lookup logic. Other types pass through that stage without indexing.

Each item finishes before the next starts. If a callback fails, evaluation
stops before an unfinished position can be reused. Dictionary collisions
use ordinary value equality within a single type. Callback errors propagate,
with StopIteration converted to RuntimeError. The direct map paths check
the output length because map can interpret that exception as exhaustion.

## Controlling overhead

Batches shorter than 16 take the direct path. Larger jobs use blocks of
up to 4,096 positions, so each stage retains at most that many keys across
all its dictionaries. Each block begins by tracking up to 64 positions
at both stages. When only intermediate values repeat, the loop
usually skips input indexing. If neither table sees a hit, the next seven
groups run through a direct pair of lazy maps. After a gap, a returning
hit keeps both tables active for another 512 positions to catch patterns
that span the gap. Every block starts fresh.

This policy can miss repeats inside direct stretches and across block
boundaries. Cheap callbacks can cost less than type checks and dictionary
work. Long stretches of expensive repeated calculations offer more work
to save. Group sizes are heuristics and do not affect the answer.
