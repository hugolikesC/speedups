# An ordered map that follows changes in reuse

Short batches go straight to the callback. For longer batches, a full pass checks exact types before any key comparison. Only a tuple of plain integers, plain strings or plain bytes of one type can use the lookup. Every other batch follows the original order with one call per position.

## Adapting within one batch

Start with 128 items and count distinct keys in encounter order. When more than three quarters of the positions would require new calls, map the block directly. Fully fresh blocks grow to at most 512 items. Otherwise evaluate missing keys once and replay the block through a dictionary.

With a populated dictionary, stream answers directly from it. Successful stretches can double in length up to 4096 positions. A missing key stops the lookup at its first occurrence. The output length marks exactly where to reconsider the next 128 items. This lets a burst end inside a block. Only dictionary reads are inside the exception handler, so a callback's own KeyError propagates.

A cycle longer than a block can appear completely fresh. When the table is empty and a block has at least 256 distinct keys, check for overlap with every 128th item in up to 4096 preceding positions. Three distinct matches justify rebuilding a lookup from those inputs and their already computed answers. Sampling never authorizes reuse by itself. Every reused answer requires an exact key match.

## Guarantees and costs

A pure function gives interchangeable immutable answers for equal supported keys. Dictionary insertion order preserves the first call order. A short callback map indicates StopIteration and raises RuntimeError before the next block. No state survives the call.

The result needs linear space. The lookup holds at most 4096 keys. Before overflow it keeps only entries needed in the current block. Slices and temporary tables are bounded by the block and history limits. Type checks and dictionaries can outweigh cheap callbacks. Sparse overlap can trigger a needless rebuild, and short bursts or cycles beyond the retained window can escape detection.
