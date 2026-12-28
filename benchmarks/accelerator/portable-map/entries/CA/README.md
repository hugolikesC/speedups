# Skip the lookup in regions with mostly new keys

A short batch goes straight to Python's map. For larger batches a pass over exact types comes before any comparison or hashing of input keys. Only homogeneous plain integers, strings or bytes qualify. Even a subclass in the final position sends the entire batch through the original callback in order. If all eligible keys equal the first, one real result fills the tuple.

The mapper divides the batch into balanced regions of at most 2048 positions. Each sample combines a contiguous prefix with spaced keys from the rest of that region. This covers short runs and can detect periodic repeats even when adjacent values differ. Two or more repeated sample positions select a shared lookup. Sampling never calls the function.

Consecutive regions with the same decision use one map loop. With no change of route the mapper produces the tuple directly. Switching routes uses a single forward iterator and an output list. An all-distinct input creates no result cache. A repetitive suffix can still trigger reuse after a distinct prefix, and a new stretch of distinct keys can bypass the cache again.

The lookup evaluates only requested keys, in order on misses. It uses exact value equality and holds at most 4096 keys per job. Larger jobs evict the least recently used entry when necessary. A skipped call always has a prior result for that key, including false or null results. Each mapped segment has a known length. A callback raising StopIteration ends the segment early, so the length check raises RuntimeError before another segment can run. Other callback errors propagate directly.

The sample uses at most 95 keys at a time. A route change needs an output list in addition to the returned tuple. Repeated keys can fall between samples or recur only across region boundaries. A few clustered duplicates can also send mostly new inputs through the cache. For cheap functions the type pass and sample hashes alone may outweigh any saved calls.
