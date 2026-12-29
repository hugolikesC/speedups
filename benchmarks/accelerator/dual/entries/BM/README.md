# Reusing results before and after preparation

A print desk rounds label orders up to sheets of ten. Orders for six and
ten labels both need one sheet, so they can share the display text
`Print 10 labels`. A second order for six can also skip the rounding.
The same distinction applies to other pairs of pure functions.

Two direct-mapped tables hold final results. The first uses the original
item as its key and the second uses the prepared value. A hit in the
second table also fills the corresponding slot in the first when that
table is active and the item is eligible. No table survives the call.

Each integer selects a slot by its remainder modulo the table width.
Strings and bytes use the remainder of their hash. Reuse requires both
the same exact primitive type and an equal key. A collision replaces
the entry after the result is known. Even strings and bytes with
identical hashes are never compared to one another. Booleans, subclasses
and other objects bypass lookup at their respective stage. Stored results
are never tested, so false values and unhashable results work normally.

## Limiting setup and storage

Fewer than 16 items go straight through nested maps. Longer jobs start
with both tables active. Each table that serves fewer than one hit per
eight requests in a 32-position block sits out the next seven blocks.
Only positions reaching preparation count toward the second decision.
When both tables pause, nested maps process the intervening items.
Pausing sets a retry position. Pure functions keep existing answers
valid, so resuming requires no clearing or rebuilding.

Each table uses two lists with at most 257 slots each. Source keys already
belong to the input tuple and results also belong to the output. To bound
extra storage, the second table skips prepared keys longer than 1,024
characters or bytes, or integers above 8,192 bits in magnitude. Temporary
input slices contain at most 224 items.

Each position finishes before the next preparation. The indexed loop
converts a callback StopIteration to RuntimeError. Nested maps can consume
StopIteration silently, so the direct path checks for a short result.
Other errors propagate.

The thresholds are heuristics. A burst of repeats can fall inside a pause.
Frequently alternating keys in the same slot can evict each other on
every access. For cheap callbacks, even type checks and slot selection
can outweigh saved calls.
