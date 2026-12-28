# Ordered batch mapping with a deferred lookup table

An empty batch returns immediately. Batches shorter than 16 use a direct
map. For larger batches the code checks exact types before any comparison
or dictionary operation on the inputs. Only a homogeneous tuple of plain
integers, strings or bytes can use a saved result. A single exception to
that rule, even in the last position, sends the entire tuple through the
direct path in order.

A constant eligible batch needs one calculation. Up to 4,096 positions
fit in one insertion-ordered dictionary. If every key is distinct, the
code maps directly. Otherwise it fills the dictionary in first-occurrence
order and looks up the answers in input order.

## When traffic changes

Longer jobs use blocks of 2,048 positions. For a block of new distinct
keys, the output already contains the correct value for each key in
dictionary order. The code records the starting position and leaves the
dictionary unfilled. If another block shares a key, the earlier values
can be attached to those keys from the output without another callback.
Disjoint traffic can skip this work entirely.

A repeated block can copy its preceding answers. A fully populated table
can also serve a different ordering by lookup alone. If a key is missing,
the code drops the tentative output for this block and forms an ordered
dictionary of its keys. Only lookup ran during that attempt, so the retry
does not repeat any callback. Matching keys use prior answers, including
false and null values. New keys run in first-occurrence order. A key that
has left the table may be evaluated again in a later block.

Direct mapping checks the result length because a callback raising
`StopIteration` can silently end a map. Both that case and an explicit
loop encountering the exception raise `RuntimeError`. Other callback
errors propagate. The lookup miss handler surrounds dictionary access
only, so it cannot absorb a callback's own `KeyError`.

## Costs and limits

The long path holds at most two block dictionaries, totaling at most
4,096 keys, plus temporary block storage and the output list and tuple.
All state is local to the call. A long unique prefix does not disable
reuse later. Cheap callbacks, isolated overlaps, late misses, heavy hash
collisions or repetition beyond the retained block can make inspection
and table maintenance cost more than direct mapping.
