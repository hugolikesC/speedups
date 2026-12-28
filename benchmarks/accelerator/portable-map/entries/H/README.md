# Bounded reuse for a first batch

`run(function, items)` returns one result per position as a plain tuple.
The function must be pure and deterministic with immutable results. A
batch of fewer than 24 items goes straight to ordinary mapping. For larger
batches the entire tuple must pass an exact type check before any key
comparison or hashing. Only homogeneous plain integers, strings or bytes
qualify. Everything else is mapped once per position in order.

## Finding repetition after a cold start

Each block of up to 2,048 positions gets a fresh decision. A block equal
to one of the last two blocks, including an equal prefix for a short final
block, can copy results from the output already built. Otherwise a lookup
can serve a block of known keys directly.

For an unfamiliar block, sample a prefix of length s, then positions s,
2s, 3s and so on, counting from zero. The step s is 64 for blocks of at
least 1,024 entries and 16 otherwise. For a period p, let m be the first
multiple of s at or above p. If m lies inside the block, positions m and
m minus p have equal keys. Both are sampled because m minus p lies in the
prefix. Even periods that do not divide the step can be detected.

The sample also checks for overlap with a sparse selection of earlier
positions. A match can justify indexing the corresponding recent input
and output slices. This recovers values from earlier direct mapping without
calling the function again. Sampling only decides whether to try a table.
Every reused result has exact value equality behind it.

## Keeping setup bounded

A candidate block uses first-occurrence dictionary order for missing keys.
When the number of distinct misses exceeds three quarters of the block
length, it uses ordinary mapping. Before adding misses that would exceed
4,096 entries, the table keeps only keys also present in this block.
The replacement fits because a block has at most 2,048 distinct keys.
A table built from earlier output covers at most two block lengths.
No lookup survives a call.

Missing keys are evaluated once each in order, then results are gathered in
input order. Stored values need no truth test. The direct and missing-key
paths check the length returned by `map` so a callback raising
`StopIteration` becomes a `RuntimeError` even if it stops on the last key.
Other callback errors propagate.

With ordinary hashing, processing is linear in batch length plus callback
work and key costs. Extra space covers the output, the bounded table and
temporary block storage. Cheap functions may favor direct mapping. The
type scan, false signs of overlap and table replacement all cost work.
Scattered repeats can evade sampling, and a displaced key may be computed
again at a later position.

Run `python3 -B -bb check.py` for deterministic checks of ordering, values,
changing traffic, mixed inputs, key collisions and failures.
