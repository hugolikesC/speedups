# When a vector search can skip 99% of the rows

For a repeated top-ten dot-product search on **8,192 clustered rows of 128 coordinates**, the fastest full native scan took **101.30 µs per query**. Bounding groups of 64 rows cut this to **8.78 µs**, an **11.54× speedup**. Both returned the same ordered row IDs. These are measured elapsed times on generated inputs using a local CPU. Shuffling the rows reversed the result.

## The useful shortcut

Suppose neighboring rows already contain similar measurements. Take the first vector in each group as a pivot. Store the largest distance from that pivot to any member. A query dotted with any row in the group can score at most the pivot's score plus the query norm times that radius. Cosine uses the same argument with normalized coordinates.

Search the group with the best estimated pivot first. Once ten rows are in hand, discard a group only if its conservative upper bound is strictly below the lower bound of the tenth score. This keeps ties in original row order even if a later group is searched first. On the clustered input the search computed 128 pivot scores and scanned just one 64-row group per query. **99.22% of ordinary row visits were skipped.** The extra pivot work is included in the timing.

The full scan shares eight interleaved rows across four queries. A second filter tests each eight-row panel after computing its products and can bypass scalar heap work. On uniform inputs it did so for 95.14% of the rows. This is different from skipping the dot products entirely.

## What changed when the same rows were shuffled

Times are median µs per query. Dot returns IDs. Cosine returns IDs and scores. Packed panels won all six comparisons among three native full scans.

| Workload | Full scan | Grouped | Full / grouped |
|---|---:|---:|---:|
| Dot, uniform | 78.52 | 110.16 | 0.71× |
| Dot, compact groups | 101.30 | 8.78 | 11.54× |
| Dot, same groups shuffled | 166.33 | 434.63 | 0.38× |
| Cosine, uniform | 103.40 | 143.49 | 0.72× |
| Cosine, compact groups | 146.12 | 34.30 | 4.26× |
| Cosine, same groups shuffled | 130.96 | 207.52 | 0.63× |

The shuffled and uniform controls skipped no groups. The radius checks cost time and grouped traversal gave up four-query reuse. Use the default full scan for unstructured data. Grouping is opt-in. Inputs arrived preordered. Budget separately for any sorting or clustering.

For clustered dot, building the grouped index took **4.670 ms**, versus **2.142 ms** for the packed scan. The difference paid back after about 28 queries at the observed rates. Logical index storage rose from 4.0625 MiB to about 4.127 MiB. Grouping uses slightly more memory. First native compilation and loading cost another **2.38 s** in the dot run and **2.67 s** in the cosine run, shared by all dense native methods in each process. Reuse a loaded index.

## Correctness and rerun

The ranking target is the mathematical order after conversion to finite binary32 inputs. The first filter uses a restricted binary32 range. Close comparisons refine in binary64, then use integer sums and exact cross-products when necessary. Displayed cosine values are approximate. Zero vectors score zero for cosine. The [numerical proof](audit/Precision.md) and the [independent exact reference](audit/README.md) cover cancellation, ties and extreme exponents.

Run in this folder with Python 3.10+ and a C11 compiler.

~~~sh
python3 -B check.py --require-native
python3 -B bench.py --rows 8192 --block 64 --repeat 7 --inner 3 --metric dot --ids-only
python3 -B bench.py --rows 8192 --block 64 --repeat 7 --inner 3 --reference
~~~

The measurements used Python 3.15.3, Apple Clang 21 and arm64 NEON on a shared host. Each round ran three batches of eight queries. The method order rotated. Seed 10273 reproduces the data and queries. Scheduling affects wall times, especially the shuffled dot run. Its full and grouped CPU times were 111.79 and 183.83 µs per query, respectively. The slowdown persisted.
