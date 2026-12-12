# Can one lookup protect both file orders?

**A promise of at most 10% extra bytes against both orders is impossible.**
Even an 80% allowance fails on this archive. A fixed file order needs a
common factor of at least **22409/11306** (about 1.982045). A lottery
needs **235609451/126531721** (about 1.862058) in expectation. Both
thresholds are attainable. They apply to every possible set of matching
files, including single matches absent from the original queries.

[Exact tables](RESULTS.md) · [Archived experiment](../README.md) · [Solver and proof](../../../labs/ranked_search/weighted/multicap/BOUNDS.md)

## Choosing a policy

Consider a maintainer who wants to keep alphabetical paths predictable
while preserving the benefit of trying short files first. The two
reference orders are `natural` (path order) and `small_first` (increasing
size, then path). The larger comparison includes these and six other
[declared orders](../plan.json). For each lookup, the comparison cost
is the lowest byte cost among those eight on that lookup.

* **Cap both at 1.90.** No fixed order works. A lottery can meet both
  limits in expectation. Its best possible expected factor against all
  eight is about 18.060.
* **Cap both at 2.** The optimum against all eight is about 21.947
  for a fixed order and 13.219 in expectation. The fixed plan uses
  22,861,887 bytes across the archived queries. The lottery averages
  23,061,415.1 bytes. The stronger worst-case guarantee here costs more
  on this particular query mix.
* **Protect path order at 1.10.** The best possible small-first cap is
  about 10.782 for a fixed order and 9.507 in expectation. A second cap
  of 10 therefore requires randomization. A second cap of 11 admits a
  fixed order, with a factor about 27.777 against all eight.
* **Require a factor of 10 against all eight.** Working backwards gives
  the smallest common caps on the two reference orders. They are
  375288/145631 (about 2.577) for a fixed order and
  177063136281/77671502432 (about 2.280) in expectation.

These decimal values are rounded for reading. Use the fractions in
[RESULTS.md](RESULTS.md) for decisions at a boundary. A lottery protects
each fixed input in expectation over a draw independent of its matches.
Individual draws can exceed the limits. For a per-lookup guarantee use
the fixed plan.

## Reproduce or change the policy

Run `python3 -B policies.py` from this directory with Python 3.10+.
It verifies the [fixture](../fixture.json) and original declaration
digests, checks the plans, and prints the saved Markdown tables. The
script uses the adjacent fixture loader and the repository's exact
solver. It needs no Git objects, external packages or network access.

For example, these commands in Python show the first three paths to try
with different limits for the two orders.

```python
from fractions import Fraction
from policies import Infeasible, load, plan_for

archive = load()
plan = plan_for(archive, natural_cap=Fraction(3, 2), small_cap=3)
if isinstance(plan.fixed, Infeasible):
    print(plan.fixed.prefix, plan.fixed.required, plan.fixed.allowed)
else:
    print("Worst factor against all eight", plan.fixed.ratio)
    for i in plan.fixed.order[:3]:
        print(archive["blocks"][i]["path"])
```

Use `None` to leave an order unprotected. To obtain a random order,
check `plan.lottery` separately for `Infeasible` and call
`plan.lottery.draw()` on success. The planner uses the sizes and orders
alone. The archived hit lists are used only to evaluate the resulting
plans.

## Why there is a hard threshold

For file $i$ of size $p_i$, let $t_i$ be the smaller of its cumulative
completion costs under the two protected orders. Protecting both by a
common factor $a$ is equivalent to finishing each file by $a t_i$ in
the chosen model. Single-file hits require these inequalities. For
multiple hits, the cost to reach the first match is no greater than
the completion cost of any one matching file. This also holds after
taking expectations.

Sort by $t_i$. For a prefix $S$ ending at $j$, let
$w=\sum_{i\in S}p_i$. A fixed order must finish the prefix by $a t_j$,
so $a\ge w/t_j$. Sorting by the same deadline attains the maximum of
these bounds. At 31 files the prefix already weighs 22,409 bytes and
its latest solo minimum is only 11,306 bytes.

In every order the size-weighted sum of completions for $S$ is at least
$g(S)=(w^2+\sum_{i\in S}p_i^2)/2$. Each file contributes its squared
size and each pair contributes a product once. Averaging over orders
preserves the bound. Hence $a\ge g(S)/\sum_{i\in S}p_i t_i$. The
37-file prefix gives $706828353/379595163$. The script constructs and
checks a lottery at that lower bound, proving it sharp. The
[general proof](../../../labs/ranked_search/weighted/multicap/BOUNDS.md)
shows why testing prefixes suffices for every instance.

For unequal caps, one fixed limit can become an absolute deadline per
file while optimizing against the other reference order. To reverse
the question, set each file's deadline to the eight-order budget times
its cheapest solo completion among all eight. Then optimize against
the two reference orders. The tables use both transformations.

## What the totals mean

This is an **exploratory follow-up** to the already opened 338-file,
32-query [workload](../PROTOCOL.md). We chose these two policies and
cap values after seeing the earlier comparison. Small-first had the
lowest total overall. Natural won the six native probes. The source
revision is `7dcd5d357cf0e5ba598617a386a899664e44ed0a`. Every assigned
file costs its full uncompressed byte length, including a matching
file. Each of the six misses costs 2,509,154 bytes. The 32 queries have
equal weight. Small-first alone costs 21,325,276 bytes and beats every
feasible plan displayed on that total.

Different optimal permutations can have different observed totals.
With no extra caps, the earlier fixed plan sorted by earliest solo
completion and cost 24,500,089 bytes. The simultaneous solver clips
deadlines at the whole archive size and breaks resulting ties by file
ID. It costs 24,247,613 bytes at the same worst factor. The script
checks both orderings.

Each reported lottery total integrates the first-hit cost of every
support permutation with exact rational probabilities. The checks also
reconstruct all 338 mean completions, verify each query's limits and
test lower bounds. For a fixed optimum $a/b$, any smaller achieved
factor differs by at least $1/(bW)$ because a permutation's ratio has
denominator at most the total size $W$. The script checks infeasibility
halfway into that gap. For lotteries it verifies a tight size-weighted
subset inequality involving the comparison factor. Each infeasible
policy instead supplies a violated inequality.

These are charged bytes. The model excludes planning, random draws,
indexes, caching, compressed storage, parallel reads, and stopping
inside a file. It supplies no elapsed-time estimate.
