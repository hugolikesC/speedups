# One search order for shared cost scenarios

A file lookup may have a common overhead per file, such as a request
charge between 0 and 10 units. Choosing the worst overhead independently
for each file would allow impossible combinations. Here one vector of
costs applies to all orders on a query. Supply several possible vectors.
The fixed plan is optimal even if any convex combination is allowed.

[Implementation](scenarios.py) · [Proof](BOUNDS.md) · [Checks](check.py) · [Independent intervals](../uncertain/README.md)

## Example

Two files have base costs 1 and 3. Every file adds the same unknown
charge $t$ in $[0,10]$. The endpoint vectors describe all possibilities.

```python
from scenarios import Infeasible, evaluate, solve

vectors = [(1, 3), (11, 13)]
orders = [(0, 1), (1, 0)]
best = solve(vectors, orders)
print(best.order, best.ratio)                       # (0, 1) and 24/13
print(*evaluate(vectors, orders, best.order))       # 1 and 24/13

forced = solve(vectors, orders, caps=[None, 1])
print(forced.order, forced.ratio)                   # (1, 0) and 4
assert isinstance(solve(vectors, orders, [1, 1]), Infeasible)
```

With file 0 first, a hit only in file 1 costs $4+2t$ compared with
$3+t$. The ratio peaks at $24/13$ at the upper endpoint. Allowing
independent charges instead gives a worst ratio of $14/3$ since the
first file could cost 11 while the other costs only 3.

The distinction can change the order itself. With base costs
`(1, 8, 5, 4)`, the same overhead range, and rivals `(2, 0, 3, 1)`
and `(2, 1, 0, 3)`, exhaustive checks find no permutation optimal for
both models.

| Order | Shared worst factor | Independent worst factor |
|---|---:|---:|
| `(2, 0, 3, 1)` | **58/33** | 38/13 |
| `(2, 0, 1, 3)` | 9/5 | **14/5** |

## Use and limits

Use Python 3.10+ with its standard library. Pass at least one cost
vector and one rival order. Each vector has the same length and uses
positive `int` or `Fraction` costs. Each rival is a fixed permutation
of all file IDs starting at zero, shared across scenarios.

* `solve(vectors, orders, caps=None)` minimizes the worst factor versus
  the cheapest supplied order for each realized cost vector and hit set.
  To constrain particular rivals, give one exact cap of at least one or
  `None` per order. All rivals participate in the comparison.
* `Optimal(ratio, order, witness)` includes a prefix proving the lower
  bound. An `Infeasible(witness)` gives a subset where no job can be
  last under the caps. Empty vectors use ratio one.
* `evaluate(vectors, orders, order)` returns one exact worst factor per
  rival for a specified fixed order.

Each tested file incurs its whole cost and a hit ends the search. No
scenario probabilities are needed. A guarantee for the supplied convex
hull need not hold outside it. The model uses one fixed order and gives
no elapsed-time guarantee.

Run `python3 -B check.py --quick` or `python3 -B check.py` here. The full
suite verifies 21,808 optimization decisions using 4,583 enumerated
candidate permutations. It tests interior mixtures, every hit set at
eleven common overheads, exact rationals, invalid inputs and larger
instances against a separate quadratic reverse scan.
