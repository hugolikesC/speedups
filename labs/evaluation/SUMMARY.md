# Choosing exact thresholds for a changing inspection queue

Suppose a warehouse assigns a priority to each item and later learns which items had defects. An inspection catches a defect for a reward, while opening a sound item costs time. How far down the queue should inspectors go as those costs change? A threshold must include everyone tied at its boundary.

On **65,536 synthetic rows with 4,096 priority levels**, a prepared index answered 128 unordered reward and penalty queries in about **27 microseconds**. The nearest comparison, sorting the requests and sweeping the same prepared hull, took 36 microseconds. That is **1.35× faster** with the index. When the requests arrived already sorted, the sweep won. These are measured Python runtimes on generated data. They exclude file parsing and any real inspection activity.

## Where the time goes

The table shows median wall times in milliseconds for seven repeats on CPython 3.15.3, macOS arm64. Each row compares the same answers. Separate pairs of trials account for small differences between index times. Ratios use unrounded measurements. A ratio below one favors the reference.

| Work for 128 settings unless noted | Reference ms | Index ms | Speedup |
|---|---:|---:|---:|
| Build cumulative counts or the search index | 2.584 | 5.816 | 0.44× |
| Build and scan every possible cut for each request | 24.851 | 5.864 | 4.24× |
| Build and use sorted divide-and-conquer on trusted input | 4.448 | 6.323 | 0.70× |
| Same comparison with identical input validation | 6.679 | 6.165 | 1.08× |
| Reuse counts and scan every cut | 23.233 | 0.027 | 851.30× |
| Reuse counts and divide the sorted queries | 1.656 | 0.028 | 58.44× |
| Reuse hull edges and binary search rational slopes | 0.074 | 0.027 | 2.77× |
| Reuse hull edges, sort queries and sweep | 0.036 | 0.027 | 1.35× |
| Sweep with queries already sorted | 0.018 | 0.026 | 0.68× |

The extra setup relative to a trusted cumulative table was 3.232 ms. Against the sorted divide-and-conquer method, the measured saving of roughly 1.63 ms per warm batch would cover that premium in about two batches. A single trusted batch was faster with divide-and-conquer. If a hull and sorted requests are already available, walk the edges in order.

## Why the answer stays exact

The fixture has 32,564 positives and 32,972 negatives. Each of 4,097 possible cuts, including rejecting all rows, gives a point whose coordinates are negatives and positives accepted. Only 95 vertices remained on the upper convex hull. A point below a segment cannot beat both endpoints for a linear payoff. If payoffs tie, take the more inclusive endpoint. The benchmark returned 54 distinct winning cuts.

For an edge gaining `x` negatives and `y` positives, taking it pays when the reward-to-penalty ratio reaches `x/y`. These breakpoints increase along the hull. The index stores their integer floors after multiplication by `M²`, where `M` is the largest positive rise on the completed hull. Distinct fractions with denominators at most `M` differ by at least `1/M²`. Binary search on these keys therefore needs at most one exact cross multiplication to resolve a query. Even a much larger query denominator cannot change the answer through rounding.

The same hull supports exact F-beta optimization. Changing the rows requires a new hull. For frequent corrections at a fixed payoff, the separate mutable rank tree updated tied AUROC and the best cut after each of 128 edits in 0.844 ms, compared with 3.067 ms using square-root-sized blocks. Its initial build and report were slower than a flat histogram scan.

## Reproduce

Run from this directory with Python 3.10 or newer. The benchmark alternates timing order, checks every answer and reports process CPU ratios as well. Results depend on hardware and data distribution.

~~~sh
python3 -B check.py
python3 -B bench.py --only ranks --rows 65536 --bins 4096 --edits 128 --seed 867 --repeat 7
~~~

See [the usage guide](README.md) for the other metrics, input format, edge cases and benchmark methods.
