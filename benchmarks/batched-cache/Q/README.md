# How much work can a batch boundary force?

A cycle of 17 IDs can require **4,112 evaluations for 4,112 requests** when each request arrives alone. With the same 16-entry cache at group boundaries, putting at most 64 requests together reduces the optimum to **80 evaluations**. That factor of 51.4 is the largest possible for these sizes.

This is a result about evaluation counts. It makes no claim about elapsed time. Evaluations can have different costs, and planning and buffering also cost time. When every ID differs, all partitions require the same work and the planner adds overhead.

## Scope and use

The result uses the scratch track. Start cold. At each retained boundary, keep the last `K` distinct IDs and their values in ordinary least recently used (LRU) order. Within a group, keep all incoming results and all new results until the group ends. The evaluator is pure and fixed, and only memoization by equal string ID can avoid an evaluation. A group containing `u` distinct IDs needs at most `K + u` cached results with this construction, plus its outputs.

`plan` is an **offline tool for the producer** when adjacent request lists may be joined before submission. It consumes the IDs once and returns a plan after the stream ends. It never evaluates a request. A live runner that owes the caller a result before receiving the next list must respect those existing boundaries. The stricter track with at most `K` results during service also has different costs.

Use Python 3.10 or newer and the standard library. From this directory, try the following example.

```python
from boundaries import plan, sharp_limits

requests = [[str(i % 17)] for i in range(4112)]
p = plan(iter(requests), max_entries=16, max_requests=64)
assert (p.split_calls, p.calls, p.distinct) == (4112, 80, 17)
assert sharp_limits(4112, 16, 64).extra_calls == 4032

example = plan([[x] for x in "abca"], 1, 3)
assert example.ends == (1, 4)
assert example.merge_savings == (0, 0, 0)
assert example.cut_penalty == (0, 1, 1)
```

The size limit counts request occurrences, including duplicates. A group contains whole adjacent lists. An original list larger than the limit raises `ValueError`. Empty lists are legal. The exclusive stops in `ends` index the original lists. Ties favor fewer groups, then the earlier last cut, recursively.

In the four-request example, keeping the first list alone and joining `b,c,a` costs three calls. Taking the longest possible first group gives `a,b,c | a` and costs four. Joining any single adjacent pair saves zero. Two cuts have to disappear together to save the call.

## The price of one cut

Write `C` for the IDs resident on entry and `U` for the distinct requests in a group. The minimum is exactly `|U − C|`. Every absent ID needs a call. A scratch dictionary achieves this bound, and ordinary LRU order can be tracked separately to discard the right entries at the end. At any retained boundary the prescribed cache depends only on the request prefix, regardless of earlier grouping.

Consider adjacent groups with ID sets `A` and `B`, and cache `D` after the first. The number of evaluations saved by joining is

```text
|A − C| + |B − D| − |(A ∪ B) − C|
    = |B ∩ ((C ∪ A) − D)|.
```

Indeed, `D` is a subset of `C ∪ A`. Each ID on the right would still be available without the cut. If `h = |B ∩ (C ∪ A)|`, the loss is at least `max(0, h − K)`. This is tight when B includes as many survivors as possible. At the other extreme the loss is at most `min(h, max(0, |C ∪ A| − K))`, attained by taking as many evicted IDs as possible. Even disjoint neighbors can waste a call. With capacity one and incoming ID `a`, splitting `b | a` costs two calls and joining costs one.

## Many cuts can charge the same reuse

Number the original lists from 1. A cut at `i` follows list `i`. Simulate ordinary LRU over all requests, even within lists. For each repeated request in list `j`, find the eviction of that ID since its previous use. If it happened in list `e < j`, record the interval of cuts `[e, j − 1]`. Otherwise record nothing.

The optimum for any chosen partition is the number of distinct IDs plus **one call per interval containing at least one retained cut**. Count repeated intervals separately. To see this, take the latest cut before the request. With a cut in the interval, the ID was evicted by then and has not been requested since. Without one, either the previous request belongs to the same group or its answer survived in the incoming cache. An eviction in list `j` itself cannot force a new call inside that list.

This gives two different diagnostics for cut `i`, stored at tuple index `i − 1`. Both describe the cut in isolation, independent of the size limit.

- `merge_savings` counts intervals consisting of that cut alone. It measures the saving from deleting only this cut from the original split.
- `cut_penalty` counts every interval covering the cut. It measures the extra work when this is the only cut kept, relative to one unrestricted group.

## Exact worst case with a size limit

Let `N` be the total requests, `L` the positive group size limit, `M` the optimal call count with all the original cuts, and `G` the optimal count after legal joins. Put `t = max(0, N − K)`. Over all streams and legal initial partitions, the largest possible extra work is

```text
max(M − G) = t − ceil(t / L).
```

For a proof, examine each chosen group. Write `m` and `g` for its calls before and after joining, and `f` for the increase in LRU occupancy across it. Both executions have the same entry and exit caches. If `g = f`, all incoming and new IDs fit, so `m = g`. Otherwise `g − f ≥ 1` and `m ≤ L`. In both cases `m − f ≤ L(g − f)`.

Occupancy increases sum to `F = min(K, distinct IDs)`. Thus `G ≥ F + ceil((M − F) / L)`. If the cache never overflows, grouping saves nothing. Otherwise `F = K`, and `x − ceil(x/L)` is nondecreasing up to `x = N − K`. This proves the bound.

For equality when N exceeds K, split a cycle of `K + 1` distinct IDs into singletons. Every request misses. The first K fill the cache and can be grouped in any legal chunks. Every subsequent group starts with exactly one cycle ID missing, namely its first request. The remaining IDs are available in scratch. Taking chunks of length L and a possible final shorter chunk attains the bound. With unlimited grouping, a long cycle costs only `K + 1` calls, so fixed K alone gives no constant factor guarantee.

`sharp_limits` also returns the exact largest ratio as a fraction. It is undefined for zero requests and equals one for `0 < N ≤ K`. Otherwise put `q = floor(t/L)`.

```text
max(M / G) = max((K + qL) / (K + q), N / (K + ceil(t/L))).
```

For `M ≥ K`, the upper bound `M / (K + ceil((M − K)/L))` grows within each block of L possible excess calls. Its values at complete block ends are nondecreasing. Only the last complete end and N can maximize it. The full cycle attains the second candidate. For the first, stop cycling after `K + qL` requests and pad to N by repeating the last ID. Those extra hits cost nothing.

## Choosing the cuts

Let `dp[j]` be the fewest charged intervals for requests through list `j`, with `dp[0] = 0`. Write each interval as `[e, r − 1]` where list `r` contains the reuse. Try every previous stop `i < j` for which lists `i + 1` through `j` fit.

```text
dp[j] = min over i of (dp[i] + number of intervals with e ≤ i < r ≤ j)
```

Intervals with `r ≤ i` have already been settled. For a later reuse, no earlier retained cut can cover the interval if the latest one is before `e`. A new interval `[e, j − 1]` therefore adds one to every current candidate with `i ≥ e`. Starts that exceed the size limit expire permanently.

The code stores differences between consecutive candidate scores. A suffix increase changes one difference. A segment tree keeps their sum and the smallest eligible prefix sum with its winning index. Expired positions keep their difference but cannot win. Append the new optimum as the score of start `j`, recording the winning previous stop for reconstruction.

For `B` lists, `N` requests, `R` recorded intervals and `D` distinct IDs, the planner takes `O(N + (B + R) log(B + 1))` expected operations with ordinary constant-cost hash lookups. It combines identical intervals in a list. Storage is `O(B + D)` metadata, including the distinct string IDs. This planning memory is separate from the execution cache.

## Verification

Run `python3 -B check.py` for a short check. Run `python3 -B check.py --extended` to enumerate all equality patterns through six requests, all initial partitions, every legal coarsening, capacities from one through the request count and all feasible size limits through that count.

The extended check makes 173,513 planner comparisons and verifies 91 pairs of sharp extrema by replaying actual scratch and LRU lists. It also compares 63 longer cases against a quadratic dynamic program using explicit cache snapshots. Additional tests cover empty lists, caller reuse of a list buffer, Unicode IDs, invalid input and the cyclic witnesses.
