# Exact top k for binary vectors

Python 3.10+, standard library. From the directory containing `binary/`, run

```sh
python3 -B binary/check.py
python3 -B binary/bench.py
```

```python
from binary import BinaryIndex

index = BinaryIndex([1, 15], dimension=4)
assert index.search([1, 1, 0, 0], 2, "dot") == [(1, 2), (0, 1)]
assert [i for i, score in index.search(3)] == [0, 1]
```

`BinaryIndex(rows, *, dimension=None)` accepts rows of 0/1 coordinates, or nonnegative integer masks with coordinate j in bit j. Specify a positive dimension for integer masks and empty indexes. Otherwise the first row sets the width. Bytes contain one coordinate per byte. `search(query, k=10, metric="cosine")` accepts either representation at the index width. Results are pairs of zero-based row ID and score, ordered by decreasing exact score then increasing ID. Dot scores are integers. Cosine display scores are rounded floats. A zero vector has cosine zero with every vector.

## Why the ordering is exact

With query weight Q, row weight w and overlap c from `(row & query).bit_count()`, dot is c and squared cosine is c²/(Qw). All scores are nonnegative. For nonzero queries the ranking therefore uses c²/w, treating zero rows as 0/1. If D is the maximum positive row weight, distinct such fractions differ by at least 1/D² by cross multiplication. The integer key `(c*c*D*D)//w` preserves every strict inequality and tie. Compare against the heap cutoff by exact cross products, computing the key only for retained rows. Later IDs lose exact ties. If all positive weights are equal, dot order already supplies cosine order.

The index stores one Python integer per row and compact unsigned weights only when needed. A search scans all masks and keeps a size-k heap. Mask operations cost time proportional to their machine-word lengths. The method suits bounded dense dimensions. Huge isolated feature IDs make integer masks expensive.

## Reproducible comparison

The checker makes 3,696 comparisons in each representation against dense coordinates and rational scores. It also exercises malformed inputs and a near-tie whose cross products differ by one in dimension 1,048,579.

The benchmark uses 2,048 random rows and k=10. All baselines use integer ranking. The dense scan computes coordinate products and uses `heapq.nlargest`. The packed alternatives use overlap counts with `nlargest` or a full stable sort. All results must agree. These are median microseconds for one repeated query over five rounds, rotating order, on a shared arm64 host. The index also returns display scores. Baselines return IDs only.

| Width and metric | Dense | Packed heap | Packed sort | Index |
|---|---:|---:|---:|---:|
| 127 dot | 18,612 | 442 | 1,113 | 221 |
| 127 cosine | 24,083 | 1,092 | 921 | 641 |
| 768 dot | 66,840 | 536 | 709 | 305 |
| 768 cosine | 68,649 | 781 | 1,230 | 580 |
| 768 uniform weight cosine | 46,191 | 443 | 654 | 283 |

For the random width-768 case, construction took 3.92 ms from masks and 18.82 ms from coordinate bytes, excluded from query time. The packed heap took 1.35× the index time for cosine in this run. Timing varies with workload and machine load.
