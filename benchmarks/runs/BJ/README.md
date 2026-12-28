# Memoized weighted runs

`engine.make((nexts, costs))` returns an independent engine. Both tables are
immutable tuples of S rows of M integers. State and symbol indices start at
zero. On symbol b in state s, charge `costs[s][b]` and move to `nexts[s][b]`.

Each `apply((start, runs))` starts with total zero and applies the tuple of
`(symbol, count)` pairs in order. It returns the final state and exact signed
total. Empty runs and zero counts have no effect. The supported ranges are
1–4096 states, 1–256 symbols, costs from −10⁹ to 10⁹ and counts from 0 to
2⁶³ − 1.

```python
from engine import make

machine = make((((1,), (0,)), ((5,), (-2,))))
assert machine.apply((0, ((0, 5),))) == (1, 11)
assert machine.apply((1, ())) == (1, 0)
```

## How it works

Zero and one step need no cache. For larger runs a 4,096-entry FIFO maps
`(state, symbol, count)` to the end state and cost of that run alone. A ring
of keys identifies the next eviction. Hits leave the ring unchanged.

On a miss, counts through eight use direct steps. For longer runs the engine
looks up the starting state in a per-symbol index. If absent, it walks until
the count ends or a state repeats. A completed orbit stores the distinct
states in order and their prefix costs, including the edge back to the first
repeated state. Every visited state gets an offset into these same arrays.

For an offset i and count n, let t = i + n. Within the array, the cost is
P[t] − P[i], where P is the prefix sum. If t reaches or passes the end L,
divide t − e by L − e, where e is the cycle entry. With quotient q and
remainder r, the destination is at j = e + r and the cost is
q × (P[L] − P[e]) + P[j] − P[i]. This also works when i lies on the cycle.

## Bounds and limitations

For R runs, expected work is O(R + sum of cold walk lengths), counting
dictionary operations and integer arithmetic as constant time. Each walk
takes at most min(count, S) steps. Exact hits and indexed runs take expected
O(1) work. Very large totals add the cost of Python integer arithmetic.

Beyond the input and total, each engine holds the FIFO, at most 16,384
recorded state positions and O(S) temporary space. Each complete orbit is
charged in full, including overlaps. The index is cleared before an insertion
would exceed its budget, so clearing costs are amortized over insertions.
Merging paths can retrace a shared suffix. Large working sets can repeatedly
evict useful results. A walk ending before cycle detection populates only
the exact cache.

Run `python3 -B check.py` from this directory with Python 3.10 or later.
