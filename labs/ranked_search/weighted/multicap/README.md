# Protect several search orders at once

Suppose the same lookup can run in several orders. You want one plan
that stays competitive with the cheapest of them on each lookup, while
also honoring separate slowdown limits for particular orders.
`many.py` computes both the best fixed order and the best distribution
over orders. Either answer can be infeasible. Every comparison uses
exact arithmetic.

Run from this directory with Python 3.10 or later. Only the standard
library and the adjacent [weighted search module](../weighted.py) are
needed.

```sh
python3 example.py
python3 check.py --quick
python3 check.py
```

## Example with two service limits

A lookup checks four compressed archive shards. Reading a shard costs
its full page count, even if it contains the match. Stop at the first
shard with a match. A miss in all four costs seven pages in any order.

Keep the newest-first policy within a factor of 4/3 and the billing
desk's policy within 3/2. Include a third support policy when deciding
which order was best for a lookup. No hit frequencies are needed.

```python
from fractions import Fraction
from many import Infeasible, protect

plan = protect(
    [1, 2, 3, 1],
    [(0, 1, 2, 3), (1, 0, 3, 2), (2, 3, 0, 1)],
    caps=[Fraction(4, 3), Fraction(3, 2), None],
)
if not isinstance(plan.fixed, Infeasible):
    print(plan.fixed.ratio, plan.fixed.order)
if not isinstance(plan.lottery, Infeasible):
    print(plan.lottery.ratio, plan.lottery.draw())
```

The best fixed order is `(0, 1, 3, 2)`. A match only in shard 2 takes
seven pages instead of the support desk's three, giving the tight
factor 7/3. The lottery achieves 56/27 in expectation. The following
table reports pages until each shard completes.

| Shard | Best solo | Tightest limit | Fixed | Lottery mean |
|---|---:|---:|---:|---:|
| 0 | 1 | 4/3 | 1 | 4/3 |
| 1 | 2 | 3 | 3 | 3 |
| 2 | 3 | 7 | 7 | 56/9 |
| 3 | 4 | 6 | 4 | 6 |

The four orders receive 25, 7, 3 and 1 tickets out of 36 respectively
for `0123`, `0132`, `1032` and `3210`. These probabilities are one
optimal solution. Both protections affect the expected optimum.

| Protected policies | Fixed factor | Expected factor |
|---|---:|---:|
| Neither | 2 | 25/14 |
| Newest first | 2 | 71/39 |
| Billing | 7/3 | 2 |
| Both | 7/3 | 56/27 |

**Choose the fixed result for a per-lookup guarantee.** The lottery
honors the bounds in expectation for any hit set chosen independently
of the draw. Some draws exceed the individual limits. This is a bound
on additive work under the stated cost model. It gives no tail-latency
or elapsed-time guarantee.

## Interface

`protect(costs, orders, caps=None, *, limits=None)` consumes iterables.
Use positive integer costs and at least one complete permutation of
IDs from zero through `len(costs)-1`. No extra orders are implied.

* `caps` has one entry per order. Each is an integer or `Fraction` at
  least one, or `None` for no protection. All orders compete in the
  best-solo comparison, regardless of protection.
* `limits` has one entry per job ID. It can further restrict that job's
  completion to an absolute nonnegative integer or `Fraction`. Use
  `None` for no restriction. Omit either iterable to disable that kind
  of restriction.
* `plan.best` and `plan.limits` give the earliest solo completions and
  effective limits by ID. The latter include the universal upper bound
  of total work. `plan.scans` counts expected feasibility probes plus
  one final envelope pass, excluding the initial cap-only check. It is
  zero for empty input or an infeasible lottery.
* `plan.fixed` gives `ratio` and `order` on success. `plan.lottery`
  gives `ratio`, `expected` by ID, `draw()` and `support()`, the latter
  yielding exact probability and permutation pairs. Its `witness`
  is a tight prefix under the **effective** deadlines at the optimum.
  An empty universe has factor one by convention.

On failure the relevant result is an `Infeasible` object with a
`prefix` of jobs whose `required` amount exceeds the `allowed` amount.
For two one-page shards and opposite solo orders, protecting both by
3/2 would require finishing both by 3/2 pages. No fixed order can do
that. A fair coin works in expectation. Tightening both to 4/3 rules
out every lottery because the sum of the two mean completions must
be three, exceeding 8/3. In general the lottery certificate compares
**cost-weighted** completions, while the fixed certificate compares
ordinary work.

## Method and checks

For $n$ jobs and $k$ orders, the solver uses $O(kn+n\log n)$ arithmetic
operations and $O(n)$ stored numbers for positive $n$. Orders may be
streamed. Integer bit lengths matter, especially with many unrelated
limit denominators. Listing all support permutations can take quadratic
time. The solver does not enumerate them to build the plan.

[BOUNDS.md](BOUNDS.md) gives the derivation, the lottery construction
and two examples where naive local tests fail. The checks enumerate
all permutations on small cases, solve a separate exact linear program
over all those columns, and verify a dual bound against every column.
They also enumerate subset inequalities, reconstruct lottery means,
test every hit set on the small examples, and cover ties, impossible
limits, invalid inputs and costs with thousands of bits. The exponential
checks are confined to `check.py` and `oracle.py`.
