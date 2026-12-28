# A fresh reuse decision for each part of a batch

Short batches go straight to map. For longer batches, a pair of maps checks
each item's exact type against the first type by identity. Reuse requires
one common type from plain integers, strings and bytes. A mismatch anywhere
forces direct evaluation of the entire tuple. This check never compares or
hashes the items, even when their classes override equality.

Eligible batches use blocks of up to 1024 positions. Adjacent identical
blocks share a result tuple. A uniform block needs one value and tuple
repetition. With an empty cache, a sample from both ends and the interior
can send a varied block straight to map. The next block gets its own
decision, so a unique prefix cannot rule out reuse later.

Otherwise dictionary insertion order gives the distinct keys in first
occurrence order. Filtering out existing entries preserves that order. If
more than three quarters of positions would need fresh calls, the block
runs directly and drops the cache. The other blocks map only the missing
keys, then gather results by key. Membership tests preserve false and null
results. A callback error propagates. A short map over a known number of
keys signals StopIteration and raises RuntimeError instead of returning a
prefix. The original StopIteration message is lost.

Before a new block can add keys, a cache larger than 3072 entries is
cleared. Even a full block then fits within 4096 distinct stored keys.
The cache lasts one call. Temporary key storage is bounded by a block.
The result blocks and the assembled tuple take linear space in total.

The type pass and block handling can outweigh cheap callbacks. Long
common prefixes, hash collisions and a poorly representative sample can
also hurt. Widely spaced repeats can miss after a cache clear. Exact
repeated blocks avoid even the individual dictionary lookups on replay.
