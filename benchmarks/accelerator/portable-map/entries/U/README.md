# Reusing work between adjacent blocks

A batch can start with distinct catalogue entries and later contain repeated labels. The mapper decides locally whether to share results. It can also recover work from a preceding block that ran directly, without first building a dictionary for that block.

Batches shorter than 96 items use direct mapping. For longer batches, a full pass checks exact type identity before any key comparison or hashing. Only homogeneous plain integers, strings or bytes qualify. Every other batch calls the function once per position in order.

## When to build an index

Each block holds up to 512 items. An exact repeat of the preceding block can reuse the whole reply. If the first key is already indexed, the mapper tries a complete lookup. A missing key discards that partial lookup without spending any callback calls.

Otherwise the mapper examines up to 16 keys at each end. It counts positions that could share an answer within the sample, from the index, or from the preceding direct block's sample. Three such positions justify grouping. For text, even fewer can qualify when they cover at least 128 characters or bytes. Length is only a rough guide to possible conversion work.

If the samples overlap and grouping is selected, the mapper pairs the preceding direct block with its already computed results. It visits distinct current keys in first occurrence order, calls the function on misses and restores all positions by exact dictionary lookup. The sample affects this choice only. No sample match substitutes for a value check. Dictionary membership also works for results such as False and None.

## Costs and limits

Before adding entries to an index with over 2,048 keys, the mapper retains only keys used in the current block. At most two blocks can then be added, so the lookup holds at most 3,072 keys. Apart from the output, storage includes this lookup, the preceding block and bounded block temporaries. Nothing survives the call.

Type checks and block handling add work on unique inputs. Sampling can miss repetition in the middle or overestimate it when only the ends repeat. Hashing long text can outweigh a cheap conversion. Index pruning can require later recomputation. Reuse requires a pure, deterministic function with immutable results.

A short direct result signals that a callback ended the map with StopIteration. Both this case and an explicit StopIteration during grouped evaluation raise RuntimeError. Other callback errors propagate.
