# Prepare just the guarded order

A search that always uses the deterministic order can skip the expected
factor solver and the construction of the lottery. [order_only.py](order_only.py)
returns the exact deterministic factor and order from [guarded.protect](guarded.py).
It reuses that implementation's input validation and linear scan for
the factor. It does not call either expected solver.

```python
from fractions import Fraction
from order_only import plan, prepare

costs = [2, 1, 1]
orders = [[0, 1, 2], [1, 2, 0]]
print(plan(costs, orders, Fraction(5, 4)))     # (Fraction(3, 1), (0, 1, 2))
family = prepare(costs, orders)
print(family.plan())                          # default cap 11/10
print(family.plan(Fraction(3, 2)))            # reuse the same deadlines
```

Costs are positive integers. The first supplied full permutation is the
favorite. Supply a cap of at least one as an integer or a `Fraction`.
`prepare` snapshots the costs, favorite, cumulative deadlines and ranked
IDs. A new cap still runs the factor scan and computes a fresh answer.
If costs or priorities change, prepare again.

## Matching the original order

The [deterministic proof](GUARDED.md) uses the smaller of the favorite
deadline and the best-solo deadline, each multiplied by its factor. The
original implementation merges both queues by scaled time, favorite first
on equality, and skips subsequent appearances. The new loop multiplies
through by the two denominators and compares integers. It drains strictly
earlier best events before an unseen favorite event. Skipping a favorite
already emitted has no effect on the output. The next unseen favorite has
a later deadline, so every pending best event is still considered in order.
Best-solo ties retain ascending ID order.

A unit cap forces the favorite. When the cap strictly exceeds the computed
factor, all best-solo deadlines are earlier, so the ranked IDs suffice.
Equality needs the usual tie rule. With equal unit costs, favorite BA,
other AB and cap 2, both scaled deadlines are 2 and B must win the tie.

For $k$ orders on $n$ blocks, one call takes $O(kn+n\log n)$ arithmetic
operations, counting validation and sorting. After preparation each cap
takes linear work and storage. Large integers still affect bit costs.
The planner depends on private helpers in this lab and should travel
with the matching [guarded.py](guarded.py).

## Planned comparison

The protocol below fixes the paired measurements before timing. It follows
an exploratory local profile of individual components. The public source
fixture and the [earlier warm searches](../../../benchmarks/weighted-search/time/RESULTS.md)
were already available.

1. Use the same eight complete priorities and 338 costs, natural favorite
   and cap 11/10. Time the full `protect` and `protect_fast` calls with
   deterministic result extraction, the original deterministic helpers
   alone, `plan`, `prepare` and a cap request on a prepared family.
   Both full controls construct their lotteries. The helper baseline
   calls the original validation, sort, fixed scan and event merge.
   `prepare` alone returns the reusable family. Other calls return
   the same factor and ID tuple. Do not read files or build a tuple of
   file references inside these timers.
2. Compare only `guarded._expected` and `fast.expected` with identical
   prevalidated costs, favorite, deadlines, ranked IDs and cap. Include
   the archive, 128 unit jobs with just ascending order or with ascending
   and descending orders at cap 11/10, and the [sharp family](SCANS.md)
   of cyclic orders at cap 29/20 for 2, 8, 32, 128 and 512 jobs.
   Keep breakpoint sorting, feasibility work, exact ratio and witness
   construction inside the timer. Exclude common preprocessing,
   deterministic order generation and lottery assembly.
3. Use two complete untimed warm-up passes, then four shuffled cyclic
   rotations of each roster with seed 820529. Every method occupies every
   position four times. Record all wall nanoseconds and compare medians
   over 24 planning trials or eight expected-only trials per method.
   Check every answer outside the timer. Keep ties, slowdowns and all
   cases. Tiny calls are sensitive to timer overhead.

The previous experiment reported a 12.565 ms median for complete guard
setup including the reference tuple. Its warm 32-query sweep medians
differed by 0.221187 ms in favor of guarded over natural. At that saving,
the earlier setup cost about 57 sweeps. Dividing new planner-only medians
by the old saving is an illustration across runs. It omits file-reference
materialization, assumes the same saving each time and does not establish a
latency guarantee. Other controls, including small files first and a packed
scan, already beat both search orders on that workload.

## Reproduce

Use CPython 3.10+ and the standard library, from this directory.

```sh
python3 -B check_order_only.py
python3 -B bench.py --check
python3 -B bench.py --json > local-plans.json
python3 -B bench.py --report local-plans.json
```

The checks and measurements accept `--repo REPO` when run from a separate
folder. They use the public fixture and planner sources from that checkout.
Rendering a saved record requires no Git operations or new timings.
