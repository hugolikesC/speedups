# Choosing which stage to cache on the first job

`run(score, post, k, payload)` starts with no result tables. It checks up to 16 keys for repetitions or existing entries and can also detect a repeated key in the middle. For a batch that fits the cache, two distinct keys from the next request can suggest that the same items will return in another order. These membership checks can each scan the current tuple. No future callback runs.

On evidence of reuse, a dictionary maps each item to its final value. Otherwise the job streams scores to the second stage. For batches of at least 32 items this path inspects the first 16 actual scores, then feeds those scores and the remaining stream to the chosen transform. Many distinct items can produce only a few scores, so the transform can get its own table. Every observation is part of the job. Sampling affects cost only.

## Why the answers are exact

For a watched entry, the cache records the item under every field read, including branch selectors. A changed field evicts its listed items before evaluation. If every previous read stays equal, determinism forces the same sequence of reads and the same result. Old subscriptions after a branch change can cause extra evictions. The reader itself is passed only to the current score call.

Equal consecutive requests can reuse a reply when no field changed. An edit to an unobserved field can also permit replay if the previous batch used the item table and had enough free writes to rule out a reset. The final batch needs no new subscriptions. Pure post results depend only on their exact integer inputs.

Uniform input is checked in full before collapsing it. For ranked output, equal value tuples have identical winners. When at least k positions share the maximum, successive searches start just past each previous match. Otherwise a stable descending sort keeps equal scores in position order.

## Costs and limits

There is no preallocation by domain size. Each table clears before its next miss after 4096 fills, bounding stale subscriptions too. With F fields the item table can hold up to 4096 times F read links. The job retains at most one previous score tuple for ranking, limited to 4096 values. Current results and sorting need linear space in batch length, in addition to the requested replies.

With ordinary hashing, mapping is linear plus callbacks, recorded reads and invalidations. Ranking takes linear work for a single winner or enough tied maxima on the fast path, and at most O(n log n) otherwise. Large integers cost more. Early duplicates followed by a unique tail can buy an unnecessary table. Late repeats can go undetected. Cheap callbacks, broad edits and repeated resets can favor direct evaluation.

Run `python3 -B -bb check.py` for hand cases and seeded comparisons with full evaluation and sorting.
