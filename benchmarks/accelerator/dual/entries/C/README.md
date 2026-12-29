# Reusing the second step of an ordered map

Each work order has its own number and a quantity of parts. A tray holds six parts. The first step rounds each quantity up to a tray count. The second creates the label. Quantities 1, 6, 7, 18 and 8 give counts 1, 1, 2, 3 and 2. Different orders can use the same label even when their other details differ.

`run(prepare, finish, items)` prepares each item once. It appends the current answer before preparing the next item. Both functions must be pure, and equal intermediate values of the same eligible type must have interchangeable results.

## When to remember a result

Jobs shorter than 24 items use two nested maps. Longer jobs start by tracking eight actual requests. A match with the last tracked key can return its answer immediately. A different key can still match an earlier request. A dictionary stores positions in the output list, so a hit can retrieve any result, including `None`, `False` or an unhashable object.

With at least one hit per eight tracked positions, the next tracked window grows up to 128 items. Otherwise the maps run directly for 32 positions, doubling that interval up to 256 after consecutive sparse windows. The next window can detect repetition after a long run of distinct keys. No extra callback calls are used to make this decision.

Only exact integers, strings and bytes qualify. Switching between eligible types clears the table before comparison. A miss with 4,096 stored keys also clears it. Other types always go directly to the second step. Only lookup positions and keys need storage beyond the output and iterator state.

Each map segment checks its output length because a callback raising `StopIteration` can silently end a map. This case raises `RuntimeError`. Other callback errors propagate.

The approach can help when many items share costly finishing work. Short bursts inside direct intervals can go unnoticed. Cheap callbacks may cost less than tracking keys, and preparation costs remain for every item.

Run `python3 -B -S -bb check.py` to check values, types, ordering, mixed inputs, table resets and exceptions.
