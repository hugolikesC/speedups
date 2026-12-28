# Bounded reuse for a single batch

Short inputs go straight to map. For longer batches, the first type must be exactly int, str or bytes. The code checks the type of every remaining item by identity before comparing or hashing any input. A mismatch sends the entire tuple to map in order. Even a subclass at the very end can change this decision. Comparing type objects by identity avoids invoking a custom metaclass's equality method.

Eligible inputs are processed in blocks of at most 2048 positions. A block equal to its predecessor can repeat the previous reply. Otherwise the previous lookup can answer a whole block in a different order. A failed lookup discards only the partial gather. No callback runs during that attempt.

Without a saved table, a constant run needs one call. For larger blocks a small sample from the start and across the block checks for repeats. An all-distinct sample sends the block directly to map. Each new block gets another opportunity to share work, so a unique prefix cannot disable reuse for the rest of the job.

For a block with repeats, an ordered dictionary groups equal values and preserves first occurrence order. The code reuses available answers and calls the function on missing keys in that order. A private marker distinguishes missing keys from valid results such as None or False. Hash collisions still require value equality. The direct map path checks the output length to turn a callback's StopIteration into RuntimeError. The explicit loop catches that error directly.

Frequent repeats and costly callbacks can justify the type scan and indexing. A sample can miss a recurring pattern. Unique keys, long common prefixes, hash collisions and cheap callbacks can make this extra work costly. The previous and current tables together hold at most 4096 distinct keys. The sample exists only on the path without a previous table. Block slices and temporary replies are bounded. Large jobs also use an output list proportional to the reply length while assembling the final tuple. No lookup survives the call.
