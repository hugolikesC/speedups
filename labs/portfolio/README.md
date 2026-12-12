# Choosing one implementation per request

[Portfolio](portfolio.py) learns which interchangeable function to call from the elapsed times of real requests. Each live request invokes exactly one implementation. No cost model, duplicate run or external package is needed. Read the [experiment summary](SUMMARY.md) for the results and limitations.

The best fixed implementation generally won on steady streams. Switching helped when the fastest choice changed enough to pay for timing and exploration.

## Run here

Use Python 3.10 or newer. The quick benchmark is a smoke test.

```sh
python3 -B check.py --quick
python3 -B bench.py --quick
python3 -B check.py
python3 -B bench.py --seed 271828 --rounds 5
python3 -B bench.py --seed 314159 --rounds 5
python3 -B overhead.py
```

The three scripts accept `--json`. Narrow a comparison with `--case topk asof --stream shuffled phases`. Set `--size` to a positive multiple of four. The default is 256 requests per stream.

## Use

```python
from heapq import nsmallest
from portfolio import Portfolio

choose = Portfolio([
    lambda q: sorted(q[0])[:q[1]],
    lambda q: nsmallest(q[1], q[0]),
])

for k in (1, 3, 1, 3, 1, 3):
    items = (6, 1, 3, 2, 2)
    assert choose.run((items, k), key=k) == sorted(items)[:k]
assert sum(choose.stats.calls) == 6
```

Methods take one argument. Pass a tuple for multiple fields. Omit `key` to share a single history. A key should be cheap, hashable and likely to recur. Useful examples include the number of results requested or a size bucket. A key identifies similar work. No inputs or outputs are memoized. Each history retains timing data and the key itself.

Use sequentially on one thread with synchronous implementations. Timing ends when a function returns, so generators, asynchronous work and deferred computation can mislead the selector. Ensure every choice has equivalent answers, exceptions and side effects on the allowed inputs. A failed call propagates immediately without retrying or changing the history. A method that repeatedly fails in its first trial can stall learning. Avoid recursive calls and latency-critical work where even one slow trial is unacceptable.

## Policy

1. Try each method on one successive request in declaration order. Pick the fastest measured duration. Clock readings use `perf_counter_ns` with a one-nanosecond floor.
2. On ordinary calls update the incumbent estimate with seven parts old estimate and one part current duration. Ignore the first reading at least twice as slow. If the next incumbent call is also at least twice as slow, reset the estimate to that reading and bring pending challenges forward. A challenge resets this streak.
3. With `k` methods, schedule a losing method of estimated duration `c` against the incumbent estimate `m` after approximately `gap × (k − 1) × max(1, c/m)` requests, rounding up. The default `gap` is 32. Cap this nominal delay at `max_gap = 256`. A queue of due methods can make the actual wait longer.
4. Give the earliest due challenger one live request. Switch if its duration is less than seven eighths of the incumbent estimate. Keep at least `min_gap = 8` requests between successive challenge numbers, including after initialization. History counts advance only on success.
5. Keep at most `max_keys = 64` histories, evicting the least recently used. Re-entering an evicted group restarts initialization. The common path takes expected constant time. Rescheduling can scan all methods. Memory grows with methods times resident keys.

The rule is deterministic given observations. Observations vary with hardware, other processes, caches and the requests themselves. Only the chosen method is observed. A dormant method can improve without immediately being discovered.

### What is bounded

In one resident group of `N` successful calls there are at most `min(N, k)` initial trials and `floor(max(0, N − k) / min_gap)` further challenges. This follows directly from the spacing rule. Evictions start new groups. There is no general wall-time bound. Two initial trials taking one and 999,999,999 units cost 500 million times as much as using the first method twice.

There is a narrower cost bound if every method has a **constant** positive duration on every request, timing is exact, and scheduling overhead is excluded. After the first `k` calls, the incumbent has minimum duration `m` and keeps winning. For `T` further calls a slower method of cost `c` and delay `D` can run at most `floor(T/D)` times. Its extra cost is at most `floor(T/D) × (c − m)`. If the delay cap never shortens any delay, then `D ≥ gap × (k − 1) × c/m`. Summing over the other methods bounds post-initialization excess by `T × m / gap`. Startup, expensive capped probes and changing data can overwhelm these savings.

## Four comparisons

| Task | Implementations | Input sizes and optional key |
|---|---|---|
| Smallest integers | Sort and slice, or a heap | 1,536 integers, key is 8 or 384 results |
| Membership | Scan, build a population set, or intersect a query set with the population | 1,024 integers, key is 2 or 64 queries |
| Literal search | Repeated substring tests or a compiled escaped alternation | 16 log pages, key is 1 or 40 terms |
| As-of timestamp join | Binary search or an advancing cursor | 2,048 sorted events, key is 32 or 2,048 sorted observations |

Membership keeps query order and duplicates. Literal search counts pages containing at least one matching status. Both precompiled term sets are available before timing. The timestamp join returns the last event index at or before each observation, with −1 for no event. See [cases.py](cases.py) for the deterministic input generators.

The small and large streams each use only one request size. Phases alternate small, large, small, large in equal blocks. Shuffling reorders the same phased requests. No method receives a winner label. The keyed policy can see the request size. The plain online policy sees only elapsed times.

### Timing protocol and results

Fixed baselines run ordinary list comprehensions without a selector. Each selector replay starts cold and includes initialization, exploration, key extraction where applicable and dispatch. Each method gets one warmup replay before timed rounds in shuffled order. All ordered outputs are checked outside timing.

The benchmark separately profiles every method on every request, taking the median of three timing passes after a warmup. **Hindsight** replays the chosen implementation per request with the resulting advance information. Its reported time includes lookup and execution but excludes the profiling passes. Noise can make this estimate slower than a fixed method. Neither online policy sees the profile. Generating inputs, preparing the reusable literal patterns and importing modules are excluded.

These are median milliseconds across five rounds on one arm64 machine with CPython 3.13.18, seed 271828. Every row contains 256 requests.

| Operation | Stream | Best fixed | Online | Keyed | Hindsight |
|---|---|---:|---:|---:|---:|
| Top-k | Small | 7.59 | 8.40 | 8.04 | 7.35 |
| Top-k | Large | 25.94 | 26.39 | 26.28 | 25.66 |
| Top-k | Phases | 25.32 | 17.33 | 16.98 | 16.16 |
| Top-k | Shuffled | 26.76 | 26.76 | 17.83 | 17.13 |
| Membership | Small | 1.65 | 1.84 | 1.87 | 1.67 |
| Membership | Large | 5.64 | 5.98 | 6.28 | 5.74 |
| Membership | Phases | 3.78 | 4.60 | 3.87 | 3.54 |
| Membership | Shuffled | 3.76 | 5.08 | 3.93 | 3.64 |
| Search | Small | 3.06 | 3.25 | 3.38 | 3.13 |
| Search | Large | 7.26 | 7.68 | 7.46 | 6.95 |
| Search | Phases | 5.38 | 6.19 | 5.59 | 5.11 |
| Search | Shuffled | 5.14 | 5.58 | 5.98 | 5.14 |
| As-of | Small | 1.43 | 1.63 | 1.75 | 1.41 |
| As-of | Large | 54.60 | 55.49 | 55.23 | 54.84 |
| As-of | Phases | 31.45 | 34.76 | 29.14 | 28.71 |
| As-of | Shuffled | 33.04 | 38.91 | 30.11 | 30.01 |

The [raw timings](raw.json) retain every fixed method, both selectors, hindsight and per-trial challenge and switch counts. They include a second five-round run on CPython 3.15.3 with seed 314159 and an exploratory three-round run on 3.13.18 with seed 90371 before the timestamp case was added. Selector settings were the same. On the second run, keyed speed relative to the best fixed method ranged from 1.02× to 1.60× on the two changing top-k streams. It lost on both changing search and membership streams. These measurements vary with system load.

[overhead.py](overhead.py) compares identity functions with and without selection. Across 50,000 requests and seven rounds on 3.13.18, the median added time was about 738 ns per request for one history and 741 ns for eight rotating keys. On 3.15.3 these estimates were 464 and 526 ns. This matters for very small jobs.

[check.py](check.py) uses an independent simulated clock to verify one execution per request, stable-cost bounds, switching, delayed rediscovery, outliers, eviction and failures. Full checks include 21,000 constant-cost calls, 55,406 randomized calls and 4,960 operation checks. All use the same selector defaults in the real timing experiments.
