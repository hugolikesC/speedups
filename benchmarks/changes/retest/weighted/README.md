# A weighted cache plan that preserves every LRU hit

A cache miss at one request can cost much more than a miss at another.
Given the next complete list of requests, choose evictions minimizing
total miss penalties. Keep **every hit of ordinary LRU at its original
position**, and finish with the same cache in the same recency order.
This lets the next list start exactly as it would under LRU. The
planner sees no requests beyond the current list.

[Reference implementation](penalties.py) · [Proof and prior work](BOUNDS.md) · [Exhaustive checks](check.py)

## Why the farthest next use can be expensive

There are two slots. At the start, A is older than B.

```python
from penalties import solve

plan = solve("CAAB", [1, 1, 1, 10], capacity=2, initial="AB")
print(plan.cost)          # 2
print(plan.misses)        # (0, 1)
print(plan.evictions)     # ((0, 'A'), (1, 'C'))
print(plan.final)         # ('A', 'B')
```

| Zero-based position | 0 | 1 | 2 | 3 | Penalty paid |
|---|---|---|---|---|---:|
| Request | C | A | A | B | |
| Penalty on miss | 1 | 1 | 1 | 10 | |
| LRU | miss | miss | hit | miss | 12 |
| Farthest next use | miss | hit | hit | miss | 11 |
| Weighted plan | miss | miss | hit | hit | 2 |

At C, the farthest rule evicts B. The weighted plan evicts A, pays
one unit to reload it, and keeps B through the last request. Both
plans preserve the hit at position 2 and end with A older than B.

Minimizing penalty can even justify more misses. For an empty two-slot
cache and `ABCDBEFGEA`, charge one unit per miss except 100 on the last
A. Farthest next use gives eight misses costing 107. The optimum keeps
A, taking nine misses costing nine.

## Interface

Run from this directory with Python 3.10+ and the standard library.
`solve(requests, penalties, capacity, initial=())` accepts iterables.

* Use stable hashable keys with consistent equality. The warm start
  lists distinct resident keys from oldest to newest.
* Capacity is a positive integer. Each key occupies exactly one slot.
  Each miss must admit its key. Eviction occurs only on a full miss.
* Give one nonnegative integer penalty per request. It is charged
  only on a miss. The same key can have different penalties at
  different positions.
* The returned `Plan` has total `cost`, a tuple of positions `misses`,
  an `evictions` tuple of `(position, victim)` pairs and the oldest-to-newest
  `final` state. At equal cost the plan minimizes the number of misses.

The code plans a trace. It does not execute a workload or fill a cache
with actual values. Requests, penalties and validity of cached values
must remain fixed throughout the list. Apply matching invalidations
between lists before passing the surviving order as `initial`.

## What the constraints cost

Matching the final LRU cache is free within a list. Once a final key
has had its last use, every key still to come fits alongside the final
keys already finished. The proof explains how to enforce this during
replay without changing the optimum.

Preserving every LRU hit can cost extra. With the same two warm keys,
requests `CBA` and penalties `[1, 1, 100]`, LRU hits B. Any plan keeping
that hit must pay 101 because it must evict A to admit C. Letting B
miss instead permits cost two at the same final state. Across many
lists a policy allowed to change boundary states could also save work
by anticipating later requests.

## Checks and cost

Run `python3 -B check.py --quick` or `python3 -B check.py`. The full
suite checks 75,810 combinations of warm states, requests and penalties
and 1,000 more random weighted cases. An independent state search tries
every legal victim, compares optima with and without the final-state
constraint, and validates the returned evictions by replay. Separate
interval checks compare the flow solver with all subsets on small inputs.

This exact reference uses linear space. For $n$ requests, $q$ initial
residents and $K$ slots its work is
$O(n+q+\min(K,n)n\log(n+1))$ with expected constant-time key operations
and unit-cost arithmetic. Planning itself may cost more than the saved
misses. The guarantee concerns the supplied penalties.

## Are the choices different on recorded workloads?

In the [application replay](CHARGES.md) the charge is one unit per evaluation
and one per field read, including repeated reads. We discover these prices
by running the evaluations separately. This artificial price model gives
more weight to long read paths and leaves out the cost of actual computation.
No weight is learned online. Both the prepass and planning time are excluded.

At 16 entries, the full-list policy and the weighted optimum each used
108,888 evaluations across 48 observations. The weighted plan saved 1,429
of 690,643 units, about 0.21%. It chose a cheaper set of misses in 272 of
2,307 frames. This small gap is specific to the data. With arbitrary
charges the loss from ignoring weights can be unbounded.

Run `python3 -B benchmarks/changes/retest/weighted/charges.py` from the
root. The script replays edits independently, verifies costs and boundary
states against the short-window and exact plans and checks call and read
counts against the [actual timed methods](../clocks/README.md).
