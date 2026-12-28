# Mapping repeated sequences in a single batch

A list of panel numbers might start with a run of new numbers, then cycle through the same bank of panels. This mapper makes a fresh reuse decision for each block of up to 2,048 positions. A unique prefix cannot rule out reuse for the rest of the batch.

Short batches go directly to Python's map. Before any equality or hash operation on inputs, the reusable path checks the exact type of every position using type and operator.is_. Only homogeneous plain integers, strings or bytes qualify. Other inputs take the direct path, which calls the function exactly once per position. Each map has a known input length. A callback that raises StopIteration would shorten the result, so the mapper raises RuntimeError in that case.

## Two forms of reuse

The first recurrence of a block's starting value within the first half suggests a possible period. Comparing the entire block with itself shifted by that distance proves every repeated position equals its counterpart. For instance, the sequence 7, 9, 4, 7, 9, 4, 7 needs the first three results twice and then the first result again. A failed comparison leaves the full block intact.

The second path gathers previously computed results by key. On a miss, a spaced sample with no duplicates can send an unfolded block directly to map. This sample never calls the function or authorizes reuse. Otherwise an insertion-ordered dictionary identifies first occurrences and filterfalse removes known keys before mapping the remainder. Gathering restores the original order, including duplicates. Membership tests use the keys, so false and missing-looking return values such as None are ordinary results.

## Costs and limits

The table is local to one call. It is cleared before a block whose length could push it above 4,096 keys. Other temporary sequences are bounded by block size, apart from the returned tuple. A key can be evaluated again after clearing or on a direct block.

Type checks, slicing and dictionary setup can outweigh cheap callbacks. Irregular repetitions can escape the sample. A repeating pattern whose first value occurs twice inside a cycle can defeat the period test. Either case may lead to extra work while preserving the answer. Hash collisions can also make dictionary operations more expensive.
