# Batch quotes from crossing cost lines

A fixed collection of plans is priced at several nonnegative integer
fees. A plan with base cost a and b units costs a + b × fee. Each quote
is the minimum **(total cost, unit count)** in lexicographic order. This
selects fewer units on a cost tie. The batch is available up front.
Replies follow the original order, including duplicates.

## Inputs

Each payload is `(kind, data, fees)` with immutable tuples.

* `route` gives incoming edges for vertices 1 through n of a directed
  acyclic graph. Each nonempty row contains pairs of earlier vertex and
  base cost. Find a minimum-cost route from 0 to n, charging per leg.
* `cover` gives a parent tuple and installation costs for a rooted tree.
  Vertex i > 0 has parent `parents[i-1] < i`. Install inspection sites so
  every edge touches a selected endpoint. Charge per installed site.
* `book` gives half-open jobs `(start, end, reward)` with start < end,
  sorted by end. Select nonoverlapping jobs, paying the fee and subtracting
  the reward for each. An empty selection is legal. The adverse batch
  uses disjoint jobs with two rewards between successive fees.

For example, a two-leg route with base cost 2 competes with a direct leg
costing 7. At fee 5 they both cost 12, so the direct route wins.

```python
from trial import optimized

rows = (((0, 1),), ((0, 7), (1, 1)))
assert optimized(("route", rows, (8, 0, 5, 0))) == (
    (15, 1), (2, 2), (12, 1), (2, 2)
)
```

## Certificates

All methods use the same scalar dynamic programs. Routes extend best
predecessors, tree nodes combine children with the parent selected or
skipped, and bookings compare skipping a job with extending the best
compatible prefix. Each booking call builds predecessor links by binary
search once for the batch.

`direct` solves every request. `strong` sorts distinct fees, solves the
endpoints and bisects unresolved ranges by rank. If both endpoints
choose the same unit count, the cheapest intercept for that count is
fixed. Its line beats every alternative at both ends, hence everywhere
between by linearity. This certifies exact interior prices even when
every total differs.

`optimized` also uses unequal endpoint slopes. Let the winning lines
be a + bx on the left and c + dx on the right. Optimal unit counts
cannot increase with the fee, since a steeper line only gets more
expensive relative to a flatter one. With b > d the right line first
wins their pairwise comparison at the integer ceiling of (c − a)/(b − d).
Split the sorted fees there. When b − d = 1, no integer slope lies
between them, so those lines settle every quote. For a larger gap
a third plan could win in the middle. Solve the two nearest requested
fees on opposite sides if still unknown, then repeat independently
inside each side. All arithmetic is integral.

**Bound on discovery.** Let H count distinct winning unit counts among
the requested fees. One count needs at most two solves. For H ≥ 2 the
crossing method needs at most 4H − 4 solves. A split excludes the right
endpoint's count on the left and the left endpoint's count on the right.
The children thus have fewer counts each and share at most one by
monotonicity. If S(h) counts splits, S(1) = 0 and S(2) ≤ 1. For h > 2
the two child counts sum to at most h + 1, so induction gives
S(h) ≤ 2h − 3. Each split adds at most two solves after the initial two.

For Q requests and U distinct fees, both batch methods use O(Q + U log U)
expected work outside the scalar solves and setup, and O(Q + U) additional
storage including output. Each requested fee is solved at most once.
A scalar solve takes linear work in edges, sites or jobs respectively.
Booking setup costs O(n log n) for n jobs. Each solve uses linear state.
The method requires a fixed feasible set, an integer unit count, affine
pricing and the stated tie rule. Dense changes can force U solves plus
all the discovery work. The implementation makes no runtime guarantee.

Run `python3 -B check.py` here with Python 3.10 or later. The checks
enumerate tiny plans, test synthetic line families, compare all ordered
replies on two seeds and print scalar call counts for direct, strong
and optimized in that order.
