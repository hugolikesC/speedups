# Reusing intermediate values in an ordered map

A parts list can contain unique codes such as 1204, 1205 and 312. Removing the last two digits identifies storage trays 12, 12 and 3. The first two parts share the sign "Tray 12" even though their codes differ. This evaluator always prepares each input. It can reuse the second stage when prepared values coincide.

## Choosing when to look up results

Jobs shorter than 16 items use nested maps. Longer jobs start by checking each prepared value in a window of 64. The last eligible key has a separate fast path for consecutive repeats. A hit keeps the evaluator checking every position.

After a window without hits, the evaluator checks the first adjacent pair of each subsequent window. If both miss, nested iterators process the remaining positions directly. A hit resumes full checking immediately after the pair. After 16 unsuccessful pairs, another full window checks for a change in traffic.

The first window and the spacing work together. If a sequence of distinct eligible keys starts repeating from the beginning, a regularly spaced check will land somewhere in the repeated prefix of 64 keys. This can expose long periods without storing the entire first pass. That argument requires the repeated prefix to be present and its keys still retained. Short runs between checks and repeats confined to unrecorded positions can go unnoticed.

## Correctness and limits

Each call that uses a cache starts with separate dictionaries for exact integers, strings and bytes. Keys map to earlier output positions, so `None`, `False` and unhashable results can all be reused. Equality is checked only within a single exact type. Booleans, subclasses and arbitrary objects go straight to the second stage. Dictionary collisions cannot conflate unequal values.

The dictionaries share a budget of 4095 keys. The most recent eligible key can occupy one additional slot. A full table survives isolated misses while hits continue. It clears after a checked window or pair without hits. This can preserve useful entries during a cycle just larger than the table, but it can also delay admission of a new set of keys. The key limit does not bound the byte size of the values.

Every position is resolved before the next preparation. A callback raising StopIteration either triggers the explicit handler or shortens the iterator output, which is checked before proceeding. Both paths raise RuntimeError. Other errors propagate. Cheap second stages and long runs of distinct keys can leave too little work to offset type checks, comparisons and dictionary setup.
