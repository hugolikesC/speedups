# Sampling reuse between two pure functions

Different keys can converge on one score. The source table stores the final answer for each retained key. A second table maps scores to final answers, so even a new key or a changed field can lead to a hit. The second table stays valid across all field changes because post depends only on its integer argument.

## Deciding when to look up scores

Only source misses enter this stage, in first occurrence order. Start with 16 lookups. During a lookup block every miss inserts exactly one entry, so the increase in table size gives the miss count. Accumulate these differences separately for each frame before any trimming. Hits require no Python counter update. If at least half the lookups hit, use another 128 lookups and test again. Otherwise pass the next 240 scores directly to post with map, then probe 16 again. No list of raw scores is needed.

From cold with positive capacity and globally distinct scores, each complete group of 256 source misses incurs 16 second table lookups. The other 240 avoid hashing the score or allocating an entry. Capacity zero restarts this policy each frame. On overflow keep the newest half capacity of insertions, rounded up. Hits do not refresh insertion order.

The check includes these single frames of 512 distinct source keys from zero through 511 with capacity 512. The counts follow from the block rule. An always memoized comparison starts empty with the same capacity.

| Score rule | Sampled lookups | Sampled post calls | Always memoized post calls |
| --- | ---: | ---: | ---: |
| Key itself | 32 | 512 | 512 |
| Key modulo eight | 512 | 8 | 8 |
| Fresh key in each 16 position probe, otherwise one | 32 | 512 | 32 |

The last row shows how a periodic stream can hide all useful reuse. A shift to unique scores can also leave a longer lookup block in progress. Even a hit can cost more than a trivial post. These counts give no timing guarantee.

## Exact replies and bounds

For watched inputs, record the keys that read each field. A true replacement invalidates those readers and removes their old dependencies. Unchanged reads force the same branches by determinism. After a full invalidation the next three change intervals use ordinary reads and flush all sources on each effective change. This can waste work on local edits. If misses exceed capacity, keep only the first capacity misses and trace only those when tracking is active. Existing hits still serve this frame. Smaller fills that overflow the source table retain a suffix of the request.

Gather results in input order, including duplicates. A valid identical frame can return the previous tuple. Identical final value sequences preserve every ranked position. Otherwise use the first maximum, a stable heap selection for small k, or a stable descending sort. A change on an empty frame can also invalidate a saved reply.

With ordinary hash costs, gathering and filling take expected linear work in frame length plus callback work. Trimming can cost another O(C) for capacity C. With F fields and E retained key to field edges, persistence takes O(C + F + E) references, with E at most C times F. Partial invalidation and pruning can scan all field groups and cost O(F times C + F) under ordinary set costs. A frame of length n needs O(n) extra references plus temporary tracked edges bounded by F times C. Ranking costs O(n) for one winner, O(n log k) with a heap and O(n log n) with sorting. Large integer operations and hash collisions can increase costs.

A runtime can reuse the block decision independently of source caching. Defer eviction until each sampled segment ends so size growth counts misses exactly. Carry only the block counters across batches and route bypassed values directly to the next pure function.
