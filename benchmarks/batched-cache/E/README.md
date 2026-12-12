# Farthest next use within a batch

**Strict track.** `candidate.run(evaluate, batches, max_entries)` returns a one-pass iterator of fresh lists. Give it plain string IDs and a pure, deterministic evaluator returning a string, integer, bytes or `None`. The cache starts empty. Each batch is visible in full, and the next batch is unknown.

```python
from candidate import run

batches = iter([list("ab"), list("acab")])
assert list(run(str.upper, batches, 2)) == [list("AB"), list("ACAB")]
```

## Policy

Use Belady’s farthest-in-future rule inside each batch. Among residents with no remaining use, evict the least recently touched. Service stays in input order. Each miss frees a slot if needed, calls the evaluator and admits the result. Earlier outputs never supply a hit.

A backward scan links each occurrence to the next one. Results needed again move into a dictionary keyed by the exact position of their next use. Other results stay in an ordered dictionary, oldest first. These dictionaries share **K slots**. A hit removes its old entry before the result is placed again. Only when every resident has a later use can eviction require a scan for the largest position. The last maximum remains an upper bound after deletion. If the bound is present, it is already the maximum.

When all requested IDs fit, keep them all. At the first full miss, move residents needed later behind untouched ones. Earlier requests are already there. Untouched residents suffice to cover every remaining miss, and actual touches restore recency order. An all-hit batch can also gather results directly and order the keys by last occurrence. A disjoint scan of distinct IDs needs no position table.

## Why every LRU hit survives

Suppose an evicted ID appears again. Before that next use, all K − 1 other residents must appear, since the victim had the latest next use. The current miss brings the count to K distinct other IDs. Ordinary LRU must therefore miss at that next use too.

If the victim never returns, every other resident either has a later use or was touched more recently than the victim. Together with the current miss, K distinct IDs outrank it at the boundary. The surviving IDs are exactly the LRU set. Their last touches give LRU order, including the relative order of untouched incoming survivors. Induction carries both guarantees across batches.

The miss count is minimal for each fixed starting cache with equal slots and compulsory admission. At the first disagreement with an optimal schedule, discard the later-needed ID instead. Keep the earlier-needed ID until the schedules coincide or it saves a miss. Until then the discarded ID cannot be needed first. Thereafter the caches differ by at most one ID on each side. Mirror common misses, swapping out the differing ID if necessary. A miss unique to the modified schedule can reunite the caches by spending the saved miss. This exchange never increases the count.

## Limits and checks

For n requests and s scans of the pending dictionary, expected bookkeeping time is O(n + sK) under ordinary hash table assumptions. Here s is at most the number of misses at capacity, giving O(nK) in the worst eviction pattern. Beyond the returned list, the general path uses O(n) temporary ID and position metadata, plus O(K) cache storage. No batch or output list is kept between calls.

Minimum calls need not minimize time. With K = 2 and requests `a b a c b a`, the policy evaluates `a b c a`. Evicting `b` at `c` and then `c` at `b` evaluates `a b c b`, also keeping every LRU hit and ending in the same order. That can be cheaper when `a` is more expensive. A cold scan of distinct keys saves no calls, and metadata can outweigh savings for cheap work.

Run the checks on Python 3.10 or newer.

```sh
python3 -B check.py
```

The suite compares actual miss positions to an independent suffix scan and ordinary LRU, checks boundary order and capacity, and enumerates every legal eviction for 6,678 small instances. It also covers longer streams, reused input lists, caller changes to output lists and exact result types.
