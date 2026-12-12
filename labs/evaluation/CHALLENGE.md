# When can a table beat binary search?

A dispatch office ranks shipments by the chance of delay. Rerouting a late shipment earns a reward. Rerouting an on-time shipment costs a penalty. Different contracts change the two prices. Each answer must give the exact priority threshold and both counts, including every shipment tied at the threshold.

On 2,048 unordered price pairs, a prepared lookup table took **157.67 µs** against **287.96 µs** for `Frontier.best_many`. That is **1.83×** for the queries and **1.15×** including construction. A sorted sweep won when contracts arrived in order. A direct scan won for a single price pair.

Run beside [ranks.py](ranks.py) with Python 3.10 or newer and the standard library. Fixtures are generated locally from fixed seeds.

~~~sh
python3 -B challenge.py
~~~

For a fixed queue, build once and reuse the same object. Rebuild after changing any rows.

~~~python
from challenge import ShareIndex, pooled

index = ShareIndex(pooled(4, [(3, True), (1, True), (1, False)]))
assert [v.threshold for v in index.best_many([(1, 2), (1, 1)])] == [3, 1]
~~~

## Measurements

Median wall times in microseconds on CPython 3.15.3, macOS arm64. Five paired rounds shuffle which method runs first, with each method first at least twice. Ratios use unrounded times. Values below one favor the reference.

| Work | Reference | Share table | Ratio |
|---|---:|---:|---:|
| Build from 16,384 rows | 1,135.92 | 1,082.00 | 1.05× |
| Build and answer 2,048 contracts | 1,436.96 | 1,246.50 | 1.15× |
| Reuse prepared indexes | 287.96 | 157.67 | 1.83× |
| Trusted presorted sweep against table | 119.00 | 154.88 | 0.77× |
| One signed scan against build and query | 1,002.33 | 1,076.29 | 0.93× |
| 64 independent eight-row jobs, one query each | 89.62 | 268.79 | 0.33× |
| Reuse with 2,112 tightly clustered contracts | 554.12 | 963.79 | 0.57× |

The first three rows and the clustered control use the optimized integer search in `Frontier` as the reference. Both builders check rows. The share table only serves utility queries. `Frontier` also prepares F-beta searches. The sweep receives valid, sorted prices for free. The signed scan checks the rows and assumes a valid price pair. The 64 small jobs each build from fresh data.

If a hull already exists, `ShareIndex(frontier.vertices)` added 33.67 µs. At the measured warm saving, about 530 similar queries would repay that cost. The 1,025-entry tuple occupied 8,248 bytes, excluding vertices, edge pairs and ranges. All 2,048 answers were checked against a separate scan of occupied cuts. Input generation, verification and file I/O are outside the timers.

## Sparse priorities

For 1,024 rows on an 18-bit scale, each timing includes preparation and 128 queries. Both compact baselines translate the answers back to original priority values. They assume trusted labels. The last case counts identical input pairs first.

| Occupied levels | Reference | Reference µs | Share µs | Ratio |
|---:|---|---:|---:|---:|
| 1,021 | Full range | 16,619.33 | 389.88 | 42.63× |
| 1,021 | Compact ranks | 497.17 | 381.21 | 1.30× |
| 32 | Compact ranks | 151.92 | 115.12 | 1.32× |
| 32 | Counter and compact ranks | 129.96 | 120.04 | 1.08× |

Most of the 42.63× gain comes from skipping empty scores. A stable list or tuple with at least 16 possible levels per observation triggers sparse counting. The quotient and remainder in base `row_count + 1` store the two counts at each occupied level. Other inputs use dense arrays, including unsized streams. Compact very wide domains before passing a generator.

## Exact choices

The generated delay probability is the squared priority divided by the squared number of levels. Scores have ties and deliberate gaps. The builder pools adjacent score groups whenever their positive-to-negative ratios fail to decrease strictly. This removes a point on or below the line joining its neighbors. A linear payoff cannot prefer that point to both neighbors. On a tie the more inclusive endpoint wins.

For an edge gaining `x` negatives and `y` positives, advance when `r*y >= p*x`. Equivalently the reward share `r/(r+p)` reaches `x/(x+y)`. Each table cell stores the winner at its left edge. A breakpoint exactly there already selects the later vertex. Only a strictly interior breakpoint can change the winner within a cell. Such cells use exact binary search over their own edges. A separate final slot handles zero penalty. The default size rounds 16 cells per vertex up to a power of two, capped at 4,096.

The ordinary hull had 62 vertices, with 55 split cells out of 1,024. Direct lookups settled 1,947 queries. In the negative control, 32 distinct breakpoints and every query fall into one cell. The extra lookup then costs time. The test also checks 729 three-level histograms and 177 prices on and immediately beside breakpoints with costs scaled by `10^70`.

For one query, `single` accumulates `(row_count + 1) * payoff + accepted_count`. One unit of payoff dominates every possible count difference. Keeping only strict improvements while scanning downward retains the highest threshold for the same set. This avoids building a hull altogether.
