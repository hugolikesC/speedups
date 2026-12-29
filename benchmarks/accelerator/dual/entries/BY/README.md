# Rechecking for repetition in a two-stage batch

A cutting list records a part name and length in millimetres. Preparation
extracts the length, and the second step rounds up to whole 25 mm units.
Both `door/51` and `shelf/51` need three units. Their different names still
allow the calculation for 51 to be shared.

Each call starts with two empty sets of dictionaries. The first maps an
input to its final answer. The second maps a prepared value to its final
answer, so even a run of distinct inputs can reuse work. On either path,
an answer is resolved before the next input reaches preparation. This
requires pure callbacks whose results depend on values alone.

## Revisiting the choice

The loop checks both tables while processing 16 real requests. An input
hit keeps both active. If only the second table gets hits, it stays
active while the first pauses for up to 63 requests. If neither gets
hits, nested maps complete up to 31 requests directly. Both checks then
resume with the dictionaries intact. The final 16 requests always get
both checks where applicable.

These short windows limit how long an unseen pattern can go unchecked.
They are heuristics. A burst entirely inside a pause can be missed, and
periodic changes can repeatedly fall in the gaps. Cheap operations or
mostly distinct values can leave too little work to offset the checks.

## Limits and correctness

Each stage partitions its 4096 available entries by exact type. Separate
integer, text and byte dictionaries keep even colliding text and byte
keys apart. Ordinary dictionary equality handles collisions within a
type. Other types, including booleans and subclasses, bypass lookup at
that stage. A private miss marker keeps false values and `None` usable
as answers. No lookup catches a callback's `KeyError`.

Before inserting beyond capacity, the largest dictionary in that stage
is cleared. The others retain their entries. A single busy type can
therefore lose all of its hits at once. Memory also includes short input
slices and the ordered output list and tuple.

An explicit callback `StopIteration` becomes `RuntimeError`. Nested
maps can consume that exception as an early end, so the direct path
checks the output length before processing any further requests.
