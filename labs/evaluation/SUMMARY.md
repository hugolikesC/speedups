# Choosing exact thresholds for a changing inspection queue

A warehouse assigns each item a priority and records any defects found. Catching a defect earns a reward, while inspecting a sound item costs time. How far down the queue should inspectors go as costs change? A threshold must include every item tied at its boundary.

On **65,536 synthetic rows with 4,096 priority levels**, a prepared index answered 128 unordered reward and penalty queries in about **27 microseconds**. Sorting the requests and sweeping the same prepared hull took 36 microseconds. That made the index **1.35× faster** on this batch. The sweep won when requests arrived in increasing ratio order. These are measured Python runtimes on generated data. They exclude file parsing and any real inspection activity.

## Where the time goes

The table shows median wall times in milliseconds for seven repeats on CPython 3.15.3, macOS arm64. Each row compares the same answers. Separate pairs of trials account for small differences between index times. Ratios use unrounded measurements. A ratio below one favors the reference.

| Work for 128 settings unless noted | Reference ms | Index ms | Speedup |
|---|---:|---:|---:|
| Build cumulative counts or the search index | 2.584 | 5.816 | 0.44× |
| Build and scan every possible cut for each request | 24.851 | 5.864 | 4.24× |
| Build and use sorted divide-and-conquer on trusted input | 4.448 | 6.323 | 0.70× |
| Same comparison with identical row validation | 6.679 | 6.165 | 1.08× |
| Reuse counts and scan every cut | 23.233 | 0.027 | 851.30× |
| Reuse counts and divide the sorted queries | 1.656 | 0.028 | 58.44× |
| Reuse hull edges and binary search rational slopes | 0.074 | 0.027 | 2.77× |
| Reuse hull edges, sort queries and sweep | 0.036 | 0.027 | 1.35× |
| Sweep with queries already sorted | 0.018 | 0.026 | 0.68× |

Setup cost 3.232 ms more than a trusted cumulative table. Against the sorted divide-and-conquer method, the measured saving of roughly 1.63 ms per warm batch would cover that premium in about two batches. Divide-and-conquer won on one trusted batch. With a hull and sorted requests, walk the edges in order.

## Why the answer stays exact

Of the generated items, 32,564 had defects and 32,972 were sound. Each of 4,097 possible cuts, including rejecting all rows, gives a point whose coordinates are negatives and positives accepted. Only 95 vertices remained on the upper convex hull. A point below a segment cannot beat both endpoints for a linear payoff. If payoffs tie, take the more inclusive endpoint. The benchmark returned 54 distinct winning cuts.

Zero penalty accepts all rows. For a positive penalty, take an edge gaining `x` negatives and `y > 0` positives once the reward-to-penalty ratio reaches `x/y`. These breakpoints increase along the hull. The index stores their integer floors after multiplication by `M²`, where `M` is the largest positive rise on the completed hull. Distinct fractions with denominators at most `M` differ by at least `1/M²`. Binary search on these keys therefore needs at most one exact cross multiplication to resolve a query. Even a much larger query denominator cannot change the answer through rounding.

The same hull supports exact F-beta optimization. Rebuild after row changes. For frequent corrections at a fixed payoff, the separate mutable rank tree updated tied AUROC and the best cut after each of 128 edits in 0.844 ms, compared with 3.067 ms using square-root-sized blocks. Its initial build and report were slower than a flat histogram scan.

## Reproduce

Run from this directory with Python 3.10 or newer. The benchmark alternates timing order, checks every answer and reports process CPU ratios as well. Results depend on hardware and data distribution.

~~~sh
python3 -B check.py
python3 -B bench.py --only ranks --rows 65536 --bins 4096 --edits 128 --seed 867 --repeat 7
~~~

See [the usage guide](README.md) for the other metrics, input format, edge cases and benchmark methods.