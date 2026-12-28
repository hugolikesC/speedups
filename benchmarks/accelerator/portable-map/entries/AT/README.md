# Defer allocation until a batch shows repeated values

The direct path applies the callback in order with a single built-in map.
Short batches take this path immediately. For longer batches the first
gate checks exact types by identity. Every position must have the same
plain integer, string or bytes type before any sampling. A mismatch even
at the end sends the entire batch through the direct path without hashing
or comparing its keys.

Each block of up to 4096 items gets an independent chance to use a table.
The sample takes short runs from both ends and every 32nd interior value.
Two or more duplicate occurrences trigger a closer look. Blocks shorter
than 32 stay direct. A batch with no promising blocks keeps its single
map. If a later block qualifies, one map consumes the preceding items
through an iterator, avoiding a copy of the prefix.

A uniform block needs one callback and tuple repetition. Otherwise a
dictionary collects keys in first-occurrence order. If more than seven
eighths of the positions are distinct, the block stays direct. For more
repetition, mapping over the keys computes each result once. Assigning
those values to the existing keys preserves their order. A bulk lookup
then reconstructs every position. Dictionary equality resolves collisions
and any immutable result, including None or False, can occupy an entry.

Every map has a known input count. A short result means the callback
raised StopIteration, so the implementation raises RuntimeError before
processing another block. Other callback exceptions propagate directly.

The type scan and sample hashing add work even on a distinct batch.
Sampling can miss periodic repetition or overstate a small cluster.
Unrelated blocks can repeat work on the same key. These tradeoffs matter
especially for cheap callbacks or long keys. Temporary keys and samples
stay within a single block. The lookup holds at most 4096 distinct keys
and is discarded after each block. A job with several blocks and reuse
also holds a list of output references while building the final tuple.
