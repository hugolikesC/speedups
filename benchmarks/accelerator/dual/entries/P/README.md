# Reusing finished values by output position

A warehouse scan might contain item codes 301, 346, 517 and 398. Dividing by 100 gives shelf numbers 3, 3, 5 and 3. A label formatter can share the result for shelf 3 even though all four item codes differ. The output still contains four labels in scan order.

`run(prepare, finish, items)` uses ordinary nested maps for fewer than 16 positions. Larger calls build two independent indexes as the answers are computed. If the first 16 inputs have no reusable repeat, the input index is dropped. Intermediate indexing continues, so fresh records can still share expensive conversions.

Each index maps a key to the first position that used it. The current position is the proposed default. A smaller position means the corresponding answer is already in the output list. An input hit skips both calls. An intermediate hit skips only `finish`. Every position finishes before the next one starts. The indexes never compare or hash an output, so false values, nulls and unhashable results work like any others.

## Exact types and limits

Integers, text and bytes have separate dictionaries. Type identity guards each lookup, including after a change of intermediate type. For runs of the same eligible intermediate type, the loop keeps the selected dictionary method. Other types, including booleans and subclasses, bypass reuse at that stage. Dictionary equality handles colliding integer hashes.

Each stage admits at most 4,096 distinct keys across all three types. Existing entries remain usable when the index fills. Later unfamiliar keys pass through without admission. All state belongs to one call. No setup or callbacks run in advance.

A mostly fresh input prefix can hide later repeats. Cheap conversions, frequently changing types, many unique values and late arrivals after saturation can favor direct mapping. The output list and its final tuple still take space proportional to the number of positions.

Run `python3 -B -S -bb check.py` to check both paths, including callback order and failures, hostile objects, mixed inputs, cache limits and repeated shelf numbers. Callback errors propagate. A callback that raises `StopIteration` produces a `RuntimeError` instead of a truncated result.
