# Reusing complete conversions and shared intermediate values

A warehouse prints an aisle sign for each box. The tags `4/a` and `4/c` both yield the aisle code `4`, which formats as `Aisle 04`. Seeing the same tag again can save both operations. Seeing a different tag for the same aisle can still save the formatting.

## Choosing work on the first call

Short inputs go straight through two nested maps. For longer inputs, a prefix and a spaced sample suggest whether whole tags recur. The map only groups sources after confirming that every item has the same exact eligible type. If all sampled keys agree, a full count can establish that one conversion suffices.

Otherwise the grouping path collects new keys in first occurrence order. Each key completes both stages before the next one starts, and the resulting dictionary supplies the answers in input order. A block entirely covered by the dictionary needs only lookups. The dictionary clears when adding a block could exceed 4,096 keys.

The second decision uses results already needed for the answer. Separate dictionaries for exact integers, strings and bytes map intermediate values to positions in the output. The current type selects a dictionary only when it changes. Positions let the map reuse any result, including false, null and unhashable values, without inspecting it. Other types bypass the dictionaries.

The initial budget for misses grows with the square root of the number of conversions, up to 256. With fewer than three hits by then, the loop switches to nested maps to limit overhead. Long jobs get a second check at the midpoint using the earlier entries. At most 4,096 intermediate keys are stored across the three dictionaries. All state belongs to one call.

## Limits and errors

A sample can miss repetitions or predict reuse that disappears later. Cheap formatting may cost less than checking a dictionary, and colliding integer hashes can add comparisons. Only exact eligible keys enter a lookup, and dictionary equality resolves collisions. The separate tables also prevent comparisons between text and bytes.

The only caught key lookup failure comes from reading the source dictionary, outside both callbacks. A callback raising StopIteration can truncate a built-in map, so each direct stretch checks its expected output length before processing can resume. Both early termination and an explicit StopIteration raise RuntimeError.
