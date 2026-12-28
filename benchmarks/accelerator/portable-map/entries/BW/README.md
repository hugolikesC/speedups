# Reuse repeated blocks in a single map

Short inputs use a direct map. For longer inputs, reuse starts only after
every element has the same exact built-in type, limited to integers, strings
or bytes. The check compares type objects by identity. A late float, boolean,
subclass or other exception to this rule sends the entire input to a direct
map without comparing or hashing any elements.

The mapper handles up to 1,024 positions at a time. A block equal to the
previous one can copy its answers. A short final block must match the
corresponding prefix exactly. Otherwise a block can use a table of recent
answers. A failed lookup during this pass has performed no callback work.

Each remaining block gets its own decision. The first 16 keys and every
sixteenth key thereafter provide a small sample. For example, a pattern
of length 37 puts the key at position 11 back at position 48. The sample
can therefore notice a repeat even when its stride misses the start of
the next copy. A diverse sample with no table hits selects a direct map.

When reuse looks promising, the next occurrence of the first key suggests
a period. Equality of the full shifted slices proves the repetition through
the last partial copy. If the test fails, the mapper uses the whole block.
Missing keys are evaluated in first-occurrence order. Exact dictionary
lookups distinguish colliding keys and preserve false and null results.
The mapper checks the number of callback results because Python map can
treat a callback's StopIteration as normal exhaustion.

The table holds at most 2,048 keys. Before adding up to 1,024 keys, the
mapper clears a table larger than 1,024. Even counting both adjacent blocks
separately gives a bound of 4,096 input keys. Output storage grows with
the input length. Scratch space is bounded by the block size.

Repetition can start after a diverse region or end mid-block. Sampling may
miss a short burst or suggest reuse for a mostly new block. Either changes
the work alone. Type checks, hashing and slicing can outweigh savings on
cheap functions. Distant repeats can outlive the table.
