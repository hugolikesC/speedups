# A fixed search order when costs are uncertain

Each file has a known lower and upper cost. You choose one order before
seeing the actual costs or which files match. For a given query the same
realized cost of a file applies to every order. The goal is the smallest
worst-case factor against the cheapest of the supplied orders on that
query. You can also require tighter guarantees against particular orders.

[Exact solver](box.py) · [Proof and cost bound](BOUNDS.md) · [Independent checks](check.py)

## Two files

The first costs between 2 and 4 units. The second costs between 1 and 11.
Try to protect both possible orders.

```python
from fractions import Fraction
from box import Infeasible, evaluate, solve

lo, hi = [2, 1], [4, 11]
orders = [(0, 1), (1, 0)]
plan = solve(lo, hi, orders)
print(plan.order, plan.ratio)                   # (0, 1) and 5
print(*evaluate(lo, hi, orders, plan.order))    # 1 and 5

guarded = solve(lo, hi, orders, caps=[Fraction(13, 2), 4])
print(guarded.order, guarded.ratio)             # (1, 0) and 13/2

blocked = solve(lo, hi, orders, caps=[4, 4])
assert isinstance(blocked, Infeasible)
print(blocked.witness)                         # (0, 1)
```

With file 0 first, the worst case is a match only in file 1 at costs
$(4,1)$. This costs five units against one. With file 1 first, a match
only in file 0 at $(2,11)$ costs thirteen units against two. Testing
only the all-low and all-high scenarios misses both extremes. A cap of
four against both orders therefore fails even for these two files.

## Interface and scope

Use Python 3.10+ and the standard library. Supply exact `int` or
`Fraction` endpoints with `0 < lo[i] <= hi[i]`. Each order must permute
all IDs from zero through `len(lo)-1`. Supply at least one order.
Optional `caps` has one entry per order, an exact factor of at least
one or `None`. All supplied orders participate in the cheapest-order
comparison.

* `solve(lo, hi, orders, caps=None)` returns an `Optimal` with the exact
  `ratio`, one minimizing `order` and a `witness` prefix forcing that
  lower bound. If no order satisfies the caps it returns `Infeasible`
  with a subset `witness` in which no job can be last.
* `evaluate(lo, hi, orders, order)` returns the exact worst factor of a
  specified order against each rival, as a tuple of fractions. Its
  maximum is that order's worst factor against the cheapest rival.
* With zero files the ratio is one by convention. With equal endpoints
  the problem reduces to known unequal costs.

Costs add. The search pays for each tested file in full and stops at
the first hit. Every combination of costs in the intervals is allowed.
If costs are tied together, for example by one common unknown opening
delay, using a containing box still gives a guarantee but can be
conservative. The optimum here concerns a fixed order. It does not
optimize random mixtures or a policy that learns costs during a search.
No elapsed-time guarantee follows without an appropriate cost model.

For $n>0$ files and $k$ rivals, the solver takes
$O(kn\log(k+1))$ arithmetic operations with or without caps. It uses
$O(n+k)$ working numbers after storing the input orders. Evaluating an
order takes $O(kn)$ arithmetic operations. Large exact integers and
rational denominators can make each operation more expensive.

## Reproduce the checks

Run `python3 -B check.py --quick` or `python3 -B check.py` from this
directory. The full check tests 16,696 small optimization or feasibility
decisions and 6,543 candidate orders. It directly compares each
candidate with its rivals at every vertex of each test box, always
using the same realized costs on both sides. It also tests the returned
witness independently at those vertices.

A separate three-file check tests every hit set at endpoints and
interior costs. The checks also include all pairs of orders through
three jobs on a small interval grid, larger randomized cases through
six jobs, exact rational endpoints, cap equalities, invalid inputs and
integers over 4,000 bits.
Separate operation counts check the release bound. With 2,000 jobs and
16 rivals there are 32,000 releases. With 500 jobs and 80 rivals there
are 40,000. These counts describe the algorithm, with no timing claim.
