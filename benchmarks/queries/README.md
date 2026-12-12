# When should a query engine prepare an index?

A [separate parcel-log test](SENSITIVITY.md) compares 64-event windows with 32,768-event windows. It includes measured break-even points and the cost of calibrating the quotes.

A direct query is often cheap once. Preparing an index can make later queries much cheaper. The hard decision comes when a caller cannot know how many more requests will arrive.

This adapts the deterministic [ski rental rule](https://www2.mathematik.tu-darmstadt.de/~disser/pdfs/scripts/OnlineOptimization.pdf#page=9), allowing different direct and prepared costs on every request. It spends at most a limited amount on the wrong choice. The bound is on a stated cost model. It cannot promise faster wall time on every input.

## Try it

From this folder with Python 3.10 or newer, using only the standard library, run

```sh
python3 -B examples.py
python3 -B check.py
python3 -B bench.py
python3 -B groups.py
```

Add `--json` to the checks or benchmarks for machine-readable results. The benchmarks include individual timings. The example prints every decision.

## Connect a pair of equivalent implementations

Run this snippet with the package installed or from the repository root. The [implementation](../../speedups/queries.py) uses only the standard library.

```python
from itertools import accumulate
from speedups import AdaptiveQuery

data = (6, 1, 2, 7, 3)
engine = AdaptiveQuery(
    direct=lambda q: sum(data[q[0]:q[1]]),
    build=lambda: list(accumulate(data, initial=0)),
    prepared=lambda prefix, q: prefix[q[1]] - prefix[q[0]],
    build_cost=len(data),
    quote=lambda q: (q[1] - q[0], 1),
)

assert engine.query((0, 5)) == 19
assert engine.costs.built_at is None
assert engine.query((1, 4)) == 10
assert engine.costs.built_at == 2
assert engine.query((2, 2)) == 0
assert engine.costs.prepared_calls == 1
```

The snippet assumes valid half-open windows. [examples.py](examples.py) checks their bounds. This model charges one addition per item in a direct sum, one addition per prefix entry, and one subtraction per prepared answer. Copying, memory access and Python overhead are outside the arithmetic model.

Use one instance per immutable snapshot. Both routes must return equivalent results. Quote each request before execution in nonnegative Python integer units. The engine calls one route, retains at most one prepared state, and stores a constant number of counters. It accepts `None` as a state. A prepared engine can still execute directly when that route is cheaper or tied.

Use sequentially. Keep callbacks independent and the prepared state reusable. The engine rejects recursive calls. Only successful requests enter `costs`. A failed first prepared answer discards the provisional state. Failed work, retries and disposal are outside the bound. Call `reset()` to forget state and accounting. A new dataset usually requires new callbacks or a new instance. Applications own any external resources that need closing.

## The rule and its guarantee

Let construction cost `B`. For request `i`, direct execution costs `dᵢ` and prepared execution costs `pᵢ`. The quotes are known before choosing that request's route. The input remains fixed, preparation has the same cost whenever performed, and route costs add independently. There are no capacity conflicts, evictions or hidden effects on future costs.

Accumulate each positive potential saving `gᵢ = max(dᵢ − pᵢ, 0)`. Build **before** the first positive-saving request that brings cumulative savings to at least `B`. From then on use whichever route costs less. With zero setup cost the first useful request builds immediately.

For any finite prefix write `M = Σ min(dᵢ, pᵢ)` and `G = Σ gᵢ`. Always running directly costs `M + G`. Building at the outset and then choosing the cheaper route costs `M + B`. A strategy with full knowledge of the future that ever builds could move construction to the beginning without increasing cost, because direct execution remains available. Hence

```text
OPT = M + min(G, B).
```

This comparator is at least as good as the better of two fixed policies, direct on every query or eager preparation followed by prepared answers only.

Before construction the online cost equals OPT. If construction occurs with prior savings `S`, the prefix now has `G ≥ B`. For every later prefix too, the engine has paid exactly `M + B + S = OPT + S`. With integral costs and `B ≥ 1`, we have `S ≤ B − 1` and `OPT ≥ B` after construction. Thus

```text
online ≤ OPT + B − 1
online ≤ (2 − 1/B) · OPT.
```

For `B = 0` the engine is optimal. For positive setup costs it is strictly cheaper than always going direct whenever `G > 2B − 1`. The bounds also add over independent snapshots with separate prepared states and no shared budget.

### Why a better deterministic worst-case factor is impossible here

Take indistinguishable requests costing one directly and zero after preparation. A deterministic policy first building on request `k` can be stopped immediately afterward. It has spent `k − 1 + B` versus `min(k, B)`. The ratio is minimized at `k = B`, where it is `2 − 1/B`. Never building has unbounded loss on long streams. This argument assumes unknown stopping time and no information about future requests. The test exercises equality for 128 setup costs.

### What if estimates are wrong?

If every true cost lies between `α` and `β` times its quote, with `0 < α ≤ β`, the actual cost of the selected route sequence is at most `2β/α` times the actual optimum. Any fixed route sequence costs at most `β` times its quoted cost, and the actual optimum costs at least `α` times the quoted optimum.

An additive alternative permits zero quotes. Let `E` be the absolute error on construction plus the sum of the larger absolute route error on each request. Every fixed plan's cost changes by at most `E`, and so does the minimum. The actual selected plan therefore costs at most `2 · OPT_actual + 3E`. Dispatch or estimation overhead excluded from the model must be added separately to either bound.

With unconstrained errors there is no finite guarantee. Let setup and direct execution each cost one, and quote zero for prepared execution. The engine builds on request one. If that prepared request actually costs a million, it spends 1,000,001 while direct spends one. Raising the hidden cost makes the ratio arbitrarily large.

## Measured tradeoffs

The [single snapshot](snapshot.json) and [mixed workload](mixed.json) measurements are medians in microseconds over seven timed rounds after a warmup, on one shared arm64 machine with CPython 3.13.18. Each trial starts with raw immutable snapshots and includes index setup and dispatch. Inputs are generated before timing. The method order is shuffled, and every result is compared with the direct calculation outside the timed region. The specialized direct and eager loops assume valid windows. The online wrapper checks bounds and quotes on each request.

On one 8,192-element snapshot, 256 wide requests took 6,238.8 µs direct, 160.9 µs eager and 303.2 µs online. In a two-query case stopping at the construction threshold, the corresponding times were 50.5, 226.2 and 215.1 µs. Here the online arithmetic cost was 16,385 against OPT of 8,194. The wall-time ratio against direct was much larger because a Python prefix construction costs more per addition than a built-in sum.

[groups.py](groups.py) tests eight independent snapshots of 8,192 elements. Every snapshot starts with the same full-width request. Some stop there. Long streams have 255 additional wide queries. The direct and eager methods each commit to one choice for all snapshots. Each online engine learns only from its own arrived requests. The last column uses extra information about the future, running directly on singletons and preparing immediately on long streams. This is optimal for the arithmetic model on this particular grid.

| Long streams out of eight | Direct µs | Eager µs | Online µs | Known length µs |
|---:|---:|---:|---:|---:|
| 0 | 250.9 | 1,223.1 | 268.8 | 269.4 |
| 1 | 8,055.5 | 1,670.2 | 639.5 | 378.7 |
| 2 | 12,563.5 | 1,162.5 | 781.9 | 581.8 |
| 4 | 25,155.0 | 1,188.5 | 1,353.8 | 732.5 |
| 6 | 37,699.0 | 1,258.0 | 1,876.0 | 1,007.1 |
| 8 | 48,679.1 | 1,210.4 | 2,355.7 | 1,212.1 |

The online rule helped against both global defaults in the two lightly reused mixtures. A caller who already knows the full workload can often make a better decision. Timing depends on distributions and runtime. Recheck the tradeoff with the real callbacks.

## Checks

The [recorded checks](checks.json) include the full run. [check.py](check.py) compares observed callback costs with an independent two-state offline dynamic program on 504,210 prefixes from 100,842 exhaustively generated streams. It also checks a 4,097-bit budget, errors and retries, reset, a prepared state of `None`, cost reversals, 1,500 perturbed streams and 1,500 signed range sums. The analytical proof covers arbitrary finite streams under the assumptions above.
