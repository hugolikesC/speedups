# Choosing one-step interventions by cost

Suppose a full request list and the per-ID charges are already available. On a full miss we can either use ordinary LRU or apply the [one-step rule](README.md). This companion chooses the cheapest combination of those actions. The decisions use a whole-frame planning pass, even though each intervention itself changes just two adjacent positions.

Run `python3 -B check_pairs.py` from this directory. The Python 3.10+ implementation uses the standard library.

```python
from pairs import optimize
from window import work

charges = {"a": 1, "b": 100, "c": 1}
plan = optimize(2, "cab", charges, initial="ab")
assert plan.starts == (1,)
assert plan.saved == 100
assert work(plan.trace, "cab", charges) == 2
```

`initial` lists the surviving residents from oldest to newest. `costs` and the optional `retire` map IDs to nonnegative integers or exact fractions. The defaults are one per evaluation and zero per eviction. `baseline` and `trace` are the ordinary LRU and selected execution traces respectively. `starts` lists zero-based intervention positions. `saved` is the reduction in the modeled charges. Each cache slot holds one answer. Every miss is admitted, with no prefetch or intervening change inside the frame.

## Exact reduction

Take the ordinary LRU trace. A position `i` is eligible if a full miss evicts `a` there, the next request is `a` and at least two slots exist. Write the cache just before that miss as `a,b,S`, oldest first, with `S` the remaining residents. Let `y` be the incoming ID.

| Action | After requesting y | After requesting a |
| --- | --- | --- |
| Ordinary LRU | `b,S,y`, miss | `S,y,a`, miss |
| Evict the second-oldest | `a,S,y`, miss | `S,y,a`, hit |

Both executions end the pair in exactly the same order. The intervention saves one evaluation of `a` and the eviction of `a`. It moves the eviction of `b` one position earlier. Its weight is therefore `costs[a] + retire[a]` for charges fixed within the frame.

Between interventions the two policies coincide. A chosen pair's second request is a hit, so another pair cannot start there. Conversely any disjoint set of eligible pairs can be executed because the traces are synchronized before each start. This is exactly maximum-weight matching on the path of request positions. The argument also permits independent choices across frames, since subsequent eager invalidation sees identical surviving entries.

For the first `j` positions, let `best[j]` be the largest possible saving. Start with `best[0] = best[1] = 0` when both indices exist. Either skip the last position for `best[j-1]`, or, if eligible, add the last pair's weight to `best[j-2]`. Keep the larger and record the decision, preferring to skip a later pair on a tie. Trace back and patch the baseline miss and eviction lists. The computation takes expected linear dictionary work in the initial cache and request list, plus linear storage. Exact rational arithmetic costs depend on operand size.

For equal savings, take the leftmost available pair greedily. In any maximum-cardinality selection, replacing its first pair by this one leaves every later pair disjoint. Apply the same argument after the chosen pair. This is precisely the immediate one-step policy. With unequal savings the earliest pair may lose. In the example it saves one while the overlapping second pair saves 100.

## Gap to unrestricted eviction

For unit evaluation costs and free retirement, an unrestricted policy can beat even the best pair selection by a factor of **K**, and this is sharp. Before its first miss, both caches hit on all requests. Divide the rest into phases beginning with an unrestricted miss and ending before the next. All requests in a phase belong to the at most K residents immediately after its first miss. LRU misses at most once per distinct ID there, since fewer than K other IDs can intervene between two uses. The pair optimizer can always choose plain LRU.

For equality start full with `x1,...,xK`. Request a fresh ID twice, then `x1` through `x(K-1)` twice each. LRU misses on the first request of every pair. Every next request repeats the incoming ID, so no intervention is eligible. The unrestricted policy evicts `xK` on the first miss and pays only that miss.

For unequal evaluation costs there is no finite ratio even with two slots. From `ab` on `ccaa`, charge one for `c` and `W` for `a`. The restricted policies pay `1+W` while dropping `b` first costs just one. Neither comparison incorporates planning overhead.

The check enumerates the actual permitted decisions recursively without an LRU eligibility list. It verifies the reconstructed trace and weighted optimum, replays the schedule and compares greedy cardinality on all 12,285 small frames from the companion test. A separate cache-state calculation allows every compulsory-admission victim and checks the unrestricted bound and its witnesses.
