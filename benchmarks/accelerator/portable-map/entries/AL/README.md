# First-batch mapping with local repeat checks

Empty jobs return immediately and singletons call the function directly. Other jobs below 64 items use a plain map. These paths skip type checks, hashing and cache construction.

For larger jobs, the first item must be an exact integer, string or byte string before a scan is worthwhile. The scan uses type identity for every item, so even a metaclass with custom equality cannot affect the decision. Any mismatch sends the entire tuple through the ordinary map in order. No input values are compared or hashed before the scan succeeds.

If the first two and last values agree, a full count can establish a constant batch. One call then supplies every output. Otherwise each block of up to 2048 positions gets its own decision. In blocks of at least 64 positions, the sample combines a consecutive prefix with regularly spaced later values. When at least one eighth of the sample positions repeat a value, the block uses a job-local cache. Other blocks map directly. This lets a repetitive region after a stream of unique values benefit from reuse, and a later diverse region can bypass the cache again.

Sampling never calls the function. Both paths visit positions in order, and cache misses call the function at the first use of a key in that cache. Standard dictionary equality resolves hash collisions and cached results may include False and None. Every map checks the number of outputs before continuing, since a callback raising StopIteration can otherwise look like normal exhaustion. Direct calls explicitly translate that exception to RuntimeError.

The cache is created only on demand. Before each cached block, the current entry count plus the block length bounds how many keys could be retained. The cache is cleared if that bound would exceed 4096. This conservative choice can discard useful entries. Block slices and samples are bounded. Multi-block jobs build an ordered list of output references before converting it to a tuple.

The scan, samples and extra storage can cost more than direct evaluation for cheap functions. A periodic input can fool the sample in either direction. Repeated prefixes can lead to unnecessary caching, and long cycles of repeated values can go undetected. A missed opportunity affects work alone, since both paths compute the same pure function.
