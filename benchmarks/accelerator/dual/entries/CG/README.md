# Reusing work in an ordered two-stage map

A schedule groups entries by hour. The first function divides a minute
number by 60 and rounds down. The second formats an hour heading. Minutes
540 through 659 are all distinct, yet the result is sixty copies of
`09:00` followed by sixty copies of `10:00`. Each heading can be formatted
once while every minute still goes through the first function.

## Finding repeats

Short batches use nested maps. Longer batches start by indexing the first
32 positions during normal evaluation. Each stage has a local dictionary
from a key to a completed output position. An input hit skips both calls.
An intermediate hit skips only the second. Even an unhashable answer can
be copied from the output list.

After a block without evidence of reuse, the mapper can process most of
the next block directly. It still checks two adjacent positions to catch
runs or the return of a longer cycle. A hit extends observation at that
stage using the distance to the earlier match. The first hit per block
refreshes the stored position. Even when intermediate reuse continues,
the mapper checks pairs of inputs for renewed repetition.

The first input hit also suggests a possible period. Before repeating
an output prefix, the mapper verifies that every input has one eligible
type and that every position beyond the prefix equals its predecessor
one period back. A single late change defeats this shortcut.

## Limits and correctness

Each stage chooses the first exact int, str or bytes type it observes
and indexes only that type. All other values bypass its lookup. Full
key equality resolves hash collisions. A table clears before admitting
a 4097th distinct key. The output list and returned tuple need space
proportional to the batch length.

The second call for one position finishes before the next first call.
Direct stretches check their output length because map treats a callback's
StopIteration as exhaustion. Both paths report this as RuntimeError.
Other exceptions propagate unchanged.

Sparse checks can miss runs between observations. A chance repeat can
trigger unnecessary indexing or a failed period check. Cheap functions,
frequent changes of type and working sets beyond the table limit can
favor direct mapping.
