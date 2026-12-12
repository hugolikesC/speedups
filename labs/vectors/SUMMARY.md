# When exact vector search can skip 99% of the rows

On **8,192 clustered rows of 128 coordinates**, finding the ten largest dot products took **101.30 µs per query** with the fastest full native scan. Bounding groups of 64 rows cut this to **8.78 µs**, an **11.54× speedup**. Both returned the same ordered row IDs. These are wall times for CPU searches on generated data. Shuffling those same rows reversed the result.

## How one pivot can stand in for 64 rows

Choose the first row of each group as its pivot. During setup, store the largest distance from the pivot to any member. For a given query, every dot product in the group is bounded above by the pivot's dot product plus the query norm times that radius. The same argument works for cosine after normalization.

Search the group with the best estimated pivot score first. Once ten rows are in hand, skip a group only if its conservative upper bound falls strictly below the lower bound on the tenth score. This preserves earlier row IDs at exact ties even when groups are visited out of order.

On compact groups, the algorithm evaluated 128 pivots and searched only one 64-row group per query. That skipped **99.22% of ordinary row visits**. The timings include the pivots. The full scan shares each panel of eight rows across four queries. On uniform dot inputs its own filter avoided heap comparisons for 95.14% of rows, after doing their dot products.

## What changes when row order changes

Times are median elapsed µs per query. Dot returns IDs. Cosine returns IDs and scores. Among three full native scans, packed panels won every comparison.

| Workload | Full scan | Grouped | Full / grouped |
|---|---:|---:|---:|
| Dot, uniform | 78.52 | 110.16 | 0.71× |
| Dot, compact groups | 101.30 | 8.78 | 11.54× |
| Dot, same groups shuffled | 166.33 | 434.63 | 0.38× |
| Cosine, uniform | 103.40 | 143.49 | 0.72× |
| Cosine, compact groups | 146.12 | 34.30 | 4.26× |
| Cosine, same groups shuffled | 130.96 | 207.52 | 0.63× |

Shuffled and uniform inputs skipped no groups. Testing radii took extra time and grouped traversal lost four-query reuse. Leave grouping off for unstructured data. The clustered rows arrived preordered. Any sorting or clustering costs extra.

To test your own data, set `block_size=64` in `DenseIndex` and inspect `skipped_rows` from `search_many(..., with_stats=True)`. Compare elapsed time against the default `block_size=0`.

For clustered dot, the grouped index took **4.670 ms** to build against **2.142 ms** for packed panels. The extra cost paid back after about 28 queries at these rates. Logical index storage grew from 4.0625 MiB to about 4.127 MiB. First compilation and loading added **2.38 s** for dot and **2.67 s** for cosine, shared by the native methods in each process.

## Correctness and reproduction

Ranking follows mathematical order on the finite binary32 inputs. The first filter uses a restricted binary32 range. Close comparisons refine in binary64, then use integer sums and exact cross-products as needed. Displayed cosines are approximate. Zero vectors score zero for cosine. The [proof](audit/Precision.md) and [exact reference](audit/README.md) cover cancellation, ties and extreme exponents.

Run here with Python 3.10+ and a C11 compiler.

~~~sh
python3 -B check.py --require-native
python3 -B bench.py --rows 8192 --block 64 --repeat 7 --inner 3 --metric dot --ids-only
python3 -B bench.py --rows 8192 --block 64 --repeat 7 --inner 3 --reference
~~~

The shared host used Python 3.15.3, Apple Clang 21 and arm64 NEON. Each round ran three batches of eight queries in rotating method order. Seed 10273 regenerates the inputs. Scheduling affected the shuffled dot run in particular. Even in CPU time, grouped took 183.83 µs against 111.79 µs for the full scan.

An independent rerun found 12.02× for clustered dot and 4.56× for clustered cosine. Grouping lost all four controls again. The [binary vector comparison](CHALLENGE.md) tests a separate shortcut for integer masks.