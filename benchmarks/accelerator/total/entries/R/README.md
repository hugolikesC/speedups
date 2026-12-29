# Sharing large results within a batch

`run` assumes pure, total callbacks and one exact key type per stage, either int, str or bytes. It samples both ends and a strided interior. Dense raw repeats prompt preparation of distinct inputs only.

The prepared tuple gets its own check. Sparse sampled duplicates enable a local `functools.cache` around the final calculation. When at least half the sample repeats, a dictionary holds one result per key. Its insertion order pairs keys with answers, then `itemgetter` restores every position. Sharing can avoid allocating the same large immutable answer many times.

Distinct keys can leave only overhead from sampling and linear temporary storage. Sampling can also miss heavy reuse. With inputs 0 through 1023, preserve the first and last 32 integers and every multiple of 32. Map all others to -1. The sample sees distinct values and misses 930 copies of one key.
