# A first batch with local duplicate detection

Jobs of up to two items return directly. Other jobs shorter than 24 items use a plain map. Both paths skip type checks and lookup setup. For larger jobs the first type must be exactly int, str or bytes, and every other type must be identical to it. This check finishes before any value comparison or hashing. A mismatch anywhere sends the entire job through the ordinary map, even if a long prefix was repetitive.

The eligible path considers blocks of up to 2048 positions. It counts the first value, so a uniform block can repeat one result. If an earlier table might cover the block, a lookup tries to assemble the answer before any new callback runs. A miss discards that partial answer.

A repeated first or last value suggests building a dictionary of the block's keys. If at least one quarter of the positions are repeats, the dictionary takes over as the reusable table. Insertion order preserves the first occurrence of each key. Each key gets its previous result if available or a fresh evaluation. A final lookup restores the order and multiplicity of positions. Membership checks allow any result, including zero, False and None. An ordinary map handles blocks that fail the probes. Each new block gets another opportunity to share results.

A map can consume StopIteration as its end signal, so its result length is checked before proceeding. Scalar calls either catch that exception explicitly or run inside a generator, where an escaping StopIteration becomes RuntimeError. Other callback exceptions propagate.

The two tables together contain at most 4096 distinct keys. Temporary input and reply slices are bounded by block size. The final tuple grows with the number of positions. Under ordinary hashing the number of lookup and comparison operations is linear. Hash collisions, long common prefixes and late lookup misses can add work. Rare repeats at the edges can trigger a discarded table, and unique edges can hide a repetitive interior. Even a successful lookup may cost more than a trivial callback.
