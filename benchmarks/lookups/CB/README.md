# First minimum by block

`make(values)` indexes a nonempty immutable tuple of integers. Each call to
`apply` takes a tuple of half-open intervals `(left, right)` with
`0 <= left <= right <= len(values)`. Replies preserve order and duplicates.
Each pair gives the minimum and its first zero-based index in the original
tuple. Empty intervals give `(None, None)`.

```python
from engine import make

index = make((-5,) + (4,) * 16 + (2, 2, 7))
assert index.apply(((1, 20), (18, 20), (3, 3))) == (
    (2, 17), (2, 18), (None, None)
)
assert index.apply(()) == ()
```

Split the tuple into blocks of 16, keeping a shorter final block if needed.
Store the least `(value, index)` pair per block. Sparse table row `k` combines
two adjacent spans from the preceding row to cover `2**k` blocks. Comparing
pairs breaks ties by the original index.

For a long interval, first include the entire blocks at both ends. If this
covers `m` blocks, the largest power of two at most `m` gives two spans, one
at each end, whose union covers all `m` blocks. Overlap cannot change a
minimum. If the winning index is in the interval, the answer is exact.
Otherwise split off the part of the winning edge block inside the interval
and combine its answer with the remainder's. That end is now aligned, so
at most two splits are needed. Intervals of at most one block in length
use a tuple slice, `min` and bounded `tuple.index`, even across a boundary.
Empty and singleton intervals return directly.

For `N` values, block width `B = 16` and `M = ceil(N / B)`, construction
takes O(N + M log(M + 1)) time. The index retains the input and stores
O(M log(M + 1)) additional references, with O(B) temporary scan space.
A batch of `q` intervals takes O(1 + qB) worst-case time and O(q + B)
space including the reply. Clipped winners can require extra lookups and
scans, especially on ordered data. Changes to the data require rebuilding.

Run `python3 -B check.py` from this directory with CPython 3.10 or later.
