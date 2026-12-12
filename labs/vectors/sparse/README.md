# Exact sparse vector search

`SparseVectorIndex` finds the highest dot products or cosine similarities in a fixed collection of signed sparse vectors. It uses only Python 3.10+ and the standard library. Queries benefit most when their features occur in few rows.

From the directory containing `sparse/`, try

```python
from sparse import SparseVectorIndex

rows = [{1: -3}, {}, {1: 1, 4: -1}, {4: 2}, {1: 2}]
index = SparseVectorIndex(rows, dimension=5, metric="dot")
q = {1: 1, 4: 1}
assert index.search(q, k=5) == [
    (3, 2.0), (4, 2.0), (1, 0.0), (2, 0.0), (0, -3.0)
]
hits, stats = index.search_with_stats(q, k=3, metric="cosine")
assert [i for i, score in hits] == [3, 4, 1]
assert stats.postings_visited == 5
```

- Supply an iterable of mappings from nonnegative integer feature IDs to finite real weights. The constructor copies the values and builds both metrics. Changes to input dictionaries leave the index unchanged.
- `dimension=None` accepts arbitrarily large nonnegative IDs. An integer dimension limits every ID to `0 <= id < dimension`, including coordinates with value zero. Neither mode allocates a dimension-sized array.
- The default metric is `"cosine"`. A per-call override leaves the index default intact. `search` and its alias `topk` return at most `k` pairs, ordered by descending score, then ascending zero-based input row ID. The default `k` is 10. Zero returns no rows. Negative values are invalid.
- `len(index)` counts all rows. `index.nnz` counts all nonzero weights. `search_with_stats` also reports nonzero query coordinates, posting visits, distinct rows with at least one overlap, and extra row IDs checked to fill the zero-score tier.

## Exactness and ordering

Exactness is relative to the following floating-point rule. Convert real weights to Python floats. For cosine, divide each vector by its largest absolute component, then divide by `math.hypot` of those scaled nonzero coordinates in increasing feature order. An all-zero vector stays zero. Unseen query features still contribute to its norm. Scaling handles vectors of subnormal values and vectors whose unscaled norms exceed the float range.

Multiply corresponding components as floats in increasing feature order and combine products with `math.fsum`. A single product already has its final magnitude. Both signs of zero rank equally. No score is clipped or compared with a tolerance. Float rounding can create ties, and other summation or normalization rules can change close rankings. Nonfinite inputs are rejected. A raw dot product can raise `OverflowError` for an overflowing product or intermediate sum, even when later terms would cancel it.

Each posting stores a row ID and its raw and normalized weights. Traversing the query in feature order generates exactly the same nonzero terms as scoring every row. The omitted terms are all zero. This gives two equivalent ways to rank the rows.

1. **Low overlap.** Store a scalar on the first hit and a list of terms only from the second hit onward. Keep the best `k` nonzero scores under the key `(-score, row_id)`. Every other nonzero score already has at least `k` better rows. Emit positives first. If there is space, examine IDs in order and accept both missing scores and overlapping rows with a zero sum. Fill any remaining slots from the retained negatives. This preserves the input order of all zero ties without materializing every untouched row.
2. **High overlap.** If the query visits at least twice as many postings as there are rows, collect products in lists addressed by row ID. Traverse those lists in input order, including empty lists, with a size-`k` min-heap keyed by `(score, -row_id)`. A later row ties or loses to every equal score already in the heap, so only a strictly larger score can displace the worst retained row. This path needs no extra zero scan.

The cutoff is a performance heuristic. Both paths are exhaustive under the scoring rule.

For `N` rows, `Q` nonzero query features, `P` posting visits and `H` touched rows, the low-overlap zero scan checks at most `min(N, k + H)` IDs. The high-overlap pass visits all `N` rows only when `N <= P/2`. With ordinary hash-table costs and fixed-width floats, the low-overlap query takes `O(Q log(Q+1) + P + H log(k+1) + k)` time and the high-overlap query takes `O(Q log(Q+1) + P + N log(k+1))`, plus input validation. Temporary space including results is `O(Q + P + k)`. Building sorts each row's nonzeros independently. The index stores one posting per nonzero and one list per distinct feature. High-overlap queries can use substantially more temporary memory than a dictionary scan.

## Checks and benchmark

From the directory containing `sparse/`, run

```sh
python3 -B sparse/check.py
python3 -B sparse/bench.py --rounds 5
```

The checks compare IDs and scores by exact equality to an independent reference that materializes all coordinates, scores all rows and sorts the entire collection. The 4,072 comparisons include all ternary three-dimensional queries against all such rows at every rank cutoff, plus seeded cases with varying density, signs, dimensions and scales. Additional cases cover one-step float differences, cancellation, empty vectors, giant feature IDs, overflow, invalid inputs and a sparse query that needs only three zero checks in a 10,000-row collection.

The benchmark generates signed integer weights uniformly from `{-3, -2, -1, 1, 2, 3}` on uniformly sampled distinct features. The default seed is 19085. The 2,048 rows and 12 queries each have 12 entries. Each query returns 10 rows. Both reference scans precompute raw and normalized dictionaries and use a size-10 heap. One scores every row directly. The other uses `set.isdisjoint` to skip the arithmetic for rows with no common feature. The reported ratio divides the faster scan time by index time. This comparison is specific to Python dictionary scans.

All three methods must return identical results before timing. Construction excludes data generation and destruction of the completed index. Search includes query normalization, ranking and result creation. Timings are medians across rounds with rotating execution order, measured with `perf_counter_ns`. The benchmark also reports the estimated query count needed to repay any additional build time. A zero means the index built at least as fast in this run. A missing payback means search saved no time.

One Python 3.15.3 run of the five-round command gave the following elapsed times. Timing varies with runtime and machine load.

| Features | Scan build ms | Index build ms | Mean postings/query | Rows touched | Extra zero checks/query |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 65,536 | 21.498 | 21.354 | 4.42 | 0.22% | 7.75 |
| 8,192 | 17.459 | 17.581 | 36.42 | 1.77% | 0 |
| 24 | 20.425 | 17.538 | 12,289.58 | 100% | 0 |
| 12 | 15.705 | 16.356 | 24,576 | 100% | 0 |

| Features | Dot best scan ms/query | Dot index ms/query | Ratio | Cosine best scan ms/query | Cosine index ms/query | Ratio |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 65,536 | 0.99288 | 0.02523 | 39.35× | 0.95107 | 0.02156 | 44.11× |
| 8,192 | 1.37874 | 0.04056 | 33.99× | 1.48094 | 0.07575 | 19.55× |
| 24 | 2.13309 | 1.50192 | 1.42× | 2.29354 | 1.58137 | 1.45× |
| 12 | 2.88308 | 3.02308 | 0.95× | 2.64906 | 2.11136 | 1.25× |

At 65,536 features the index touched only 4.42 rows per query on average, so zero-score handling filled much of the top ten. At 12 features every coordinate was present and the dot search lost to the faster scan. For a different overlap pattern, vary `--dimensions`, `--rows`, `--queries`, `--width`, `--k` or `--seed`. Every requested dimension must be at least the width.

**Feature frequency matters.** To keep the wide dimension and force one common feature in every row and query, run

```sh
python3 -B sparse/bench.py --shared 1 --dimensions 65536 --rounds 5
```

The parameter `--shared` reserves that many of the existing entries in each vector. In this additional run the average rose to 2,051.92 posting visits and every row was touched. Build times were 12.138 ms for the scans and 11.886 ms for the index. Dot search took 0.31434 ms/query against the better scan at 1.04767 ms/query (3.33×). Cosine took 0.29450 against 1.00670 ms/query (3.42×). A single common feature removed much of the benefit even though the number of stored entries stayed constant.
