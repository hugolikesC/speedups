# Reuse finished answers by position

A shelf labeler receives bin codes such as `r-05`, `r-17` and `p-04`. Preparation extracts the aisle. Formatting yields `Aisle R`, `Aisle R` and `Aisle P` in order. The first two bins can share the formatting even though their full codes differ.

Each dictionary stores the position of a completed answer. At position i, `setdefault(key, i)` looks up the key and inserts i on a miss. An earlier index points straight into the output. Returning i means this call must finish the computation before proceeding. The stored positions distinguish misses from every possible answer, including zero, False, None and unhashable objects.

## Where lookups happen

Jobs of fewer than eight items run directly. Larger jobs process blocks of up to 2048 items. The input lookup can skip both stages. In a block of more than 32 items, a small sample from both ends and every sixteenth item in between must show a repeat of one eligible type to enable this lookup. Shorter blocks simply try the first item's type if eligible. Every admission checks the actual item type. Sampling never calls either function.

The intermediate lookup operates independently, including when the inputs appear unique. Separate dictionaries for exact integers, strings and bytes avoid cross-type comparisons. Other values pass through without hashing or equality checks. A callback failure ends the job immediately. StopIteration becomes RuntimeError. A callback KeyError propagates unchanged.

## Bounds and costs

Each stage holds at most 4096 distinct reuse keys. The input dictionary clears when a block might exceed the bound or a different type becomes active. The intermediate dictionaries share one budget. When a block fits even with all misses, no per-item capacity check is needed. Otherwise the code tracks remaining slots on insertions. At capacity it switches to `get` and clears only when a new eligible key actually arrives. A full working set can therefore continue to hit across block boundaries.

Both lookups start empty on every call. Normal dictionary costs give linear work in the item count plus callback costs. Long keys and hash collisions can add work. Cheap functions and streams of new values may favor direct mapping. Sampling can miss dispersed input repeats, and cycling through more keys than fit can repeatedly discard useful entries.
