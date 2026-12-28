# Mapping a batch with bounded reuse

Empty jobs return immediately. Below 32 items the function goes straight to a map with a length check. Longer jobs can reuse results only after checking that every element has the same exact type, one of int, str or bytes. The check compares type objects by identity. Mixed inputs and subclasses go through the original callback in order without hashing or comparing items.

For an eligible uniform batch, one evaluation supplies every position. Other batches of up to 4096 items fit in one block. Larger jobs use 2048-item blocks. Each block gets a fresh chance to group duplicates, so an initial run of distinct items cannot rule out reuse later.

An exact repeat of the preceding block reuses its reply. Otherwise a block can be served entirely by dictionary lookups. A lookup miss discards only the partial lookup result. No callback has run during that attempt. The algorithm reserves room for the entire block, clearing the table if necessary, and collects missing keys in insertion order. An entirely new block of distinct keys takes the direct path and drops the table. Other blocks evaluate each missing key once and expand results in input order. Dictionary membership is independent of the returned value, including false values and None.

Every callback map has a known input count. A shorter result means the callback raised StopIteration and causes a RuntimeError. Other callback exceptions propagate.

The lookup holds at most 4096 distinct keys, including pending misses. Temporary key and result containers are bounded by the block size. The final tuple grows with the job. Reuse can help with expensive repeated conversions. Cheap callbacks and mostly distinct keys can make type checks, hashing and block assembly cost more than a direct map. A late lookup miss can require another pass over the block, and evicted items can require another evaluation.
