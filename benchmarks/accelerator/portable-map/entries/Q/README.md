# Sharing work when repetition starts late

`run(function, items)` returns a tuple in input order. The function must be
pure and deterministic, with interchangeable immutable results for equal
values of the same supported type. All lookup state belongs to one call.

Tuples shorter than 32 go straight to `map`. For longer tuples the code
allows reuse only after checking that every item has the same exact type,
one of `str`, `bytes` or `int`. An unsupported item anywhere sends the
whole tuple through direct evaluation. The type check uses identity on
types, so even a hostile key or metaclass needs no comparison or hash.
Direct evaluation calls the function once per position in order.

## A local decision

Each block of up to 512 positions gets a fresh decision. A block equal to
its predecessor can reuse the entire answer. If its first key recurs within
64 positions, the code tries that distance as a period. Equality of the two
overlapping slices proves that every position after the first cycle matches
the position one cycle earlier. The output can then repeat that cycle and
include a final partial copy.

Otherwise the code samples up to 32 positions, spaced backwards from the
end. It compares the weight of all sampled items with that of distinct
sampled keys missing from the cache. Each integer has unit weight. Text and
bytes have weight eight plus their length, allowing a repeated long record
to matter even among short, unique labels. The fixed part accounts for work
per item and gives empty strings a positive weight. At least one eighth
apparent saving triggers indexing. These weights are a heuristic.

The sample never calls the function. On the indexed path, a dictionary
keeps new keys in first-occurrence order. Only misses are evaluated, and
exact lookups restore all positions, including results of `None` or
`False`. A collision cannot establish equality. Every map over the
callback checks the result count because Python can silently end iteration
if a callback raises `StopIteration`. A short result raises `RuntimeError`.

## Costs and limits

The cache holds up to 3072 keys. Space for the preceding and current blocks
keeps the combined key bound at 4096. A block that might exceed the cache
budget starts a fresh table. Apart from the output and bounded block
storage, no history accumulates. For ordinary hashes and bounded key sizes,
work outside the callback is linear in the number of positions.

A changing batch can expose a cycle or repeated long records after a unique
prefix. The type scan and probes cost extra on cheap functions. A regular
sample can miss a cycle or overstate repetition. Length poorly predicts
work for a constant-cost callback, and comparing or hashing long records
can itself be expensive.

Run `python3 -B -bb check.py` for differential, error and call-order checks.
