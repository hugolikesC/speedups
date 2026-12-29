# Reuse a result by its output position

A packing list holds quantities of tiles. A carton fits twelve tiles.
The first step rounds a quantity up to a carton count. The second prints
a label such as `C02`. Quantities 13 and 23 are different inputs but
need the same label. Repeating 13 can also skip the carton calculation.

## Lookups

Each stage has a private dictionary from a key to an output position.
At position i, `setdefault` returns i on a miss and a smaller position
on a hit. The smaller position already has its final answer because each
item finishes before the next starts. This needs one dictionary operation
per attempted lookup. Any answer can be reused, including zero, False
and None. No answer doubles as a missing marker.

An index accepts one exact type at a time, chosen from int, str and
bytes. Other types bypass it. At the start of a fresh probe a different
eligible type can take over after clearing that index. This keeps text
and bytes separate and prevents comparisons with subclasses. Dictionary
equality resolves collisions.

## When to keep indexing

Batches below 64 items use nested maps directly. Otherwise the first
16 positions supply real answers and a hit count for each stage. An index
with a hit on at least one in eight positions stays active for the next
128 positions, then faces the same test again. If both stages fall short,
nested maps handle a stretch starting at 64 positions. These stretches
double up to 1,024 between probes while hits remain scarce.

Each index can hold up to 4,096 keys. If the next window might overflow
it, lookups switch to read-only `get` with the same position convention.
A fresh probe can clear the index to admit new keys. All storage is local
to one call. In addition to the output and indexes, the direct path can
slice up to 1,024 input references.

The thresholds are heuristics. A short burst of repeats can fall between
probes, and a stage can miss a shift to another type. Cheap callbacks
may cost less than the lookup machinery. The direct path checks the
number of results because map can swallow a callback's StopIteration.
Both paths report it as RuntimeError. Other callback errors propagate.
