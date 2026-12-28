# Keeping a single map for distinct batches

Short batches go straight to the callback. For longer inputs, a full pass over the types permits reuse only for a single exact type among integers, strings and bytes. Mixed inputs, subclasses and other objects go through one ordinary map. The gate never compares or hashes an input value.

For each block of up to 2,048 items, the selector samples pairs of neighbors at intervals. This can reveal consecutive duplicates and repeated sequences of integer codes. A sample of at least 16 positions with at least one repeated occurrence per 16 positions triggers reuse. These cutoffs are heuristics. If no block qualifies, the whole tuple goes through one map. A later qualifying block can still benefit after a distinct prefix. The prefix is evaluated first.

## Exact reuse

Within a qualifying block the first recurrence of its opening value suggests a period. A match across the entire overlap proves that the first period generates the block, including any partial final copy. In that case only the first period needs evaluation. Otherwise the entire block is processed.

A complete cache hit needs just a lookup per requested value. On a miss an insertion-ordered dictionary identifies the first occurrences, and the callback runs for the missing keys in that order. Dictionary equality handles hash collisions. Repeating the verified period of outputs preserves every position. Values such as False and None remain valid results.

A direct map that ends early signals a callback StopIteration through its short length. Both paths raise RuntimeError in that case. Other callback errors propagate.

## Costs and limits

The type pass and sampling add work even for entirely distinct items. Sampling can miss repetitions or favor an unrepresentative part of a structured input. On uneven traffic a failed cache lookup can cost an extra partial pass. Cheap callbacks may be better served by a plain map.

The cache starts each block with at most 2,048 keys and can gain at most 2,048 more. It is cleared after a block if it exceeds the starting limit. All samples, period checks and temporary dictionaries fit within one block each. A job using reuse also builds an output list before constructing its final tuple. Nothing is retained for another call.
