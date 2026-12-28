# Leftmost range minima

`Whole(spec)` and `Basic(spec)` take an immutable tuple of 1 to 2³¹ integers
between −10⁹ and 10⁹ inclusive. Each `apply` takes a tuple of zero-based
intervals with `0 <= left <= right <= len(spec)`. The right endpoint is
excluded. Replies preserve order and duplicates. Each pair gives the minimum
and its first index in the original tuple, or `(None, None)` for an empty
interval.

```python
from controls import Basic, Whole

for factory in (Whole, Basic):
    engine = factory((8, -2, -2, 4))
    assert engine.apply(((0, 3), (2, 4), (1, 1), (0, 3))) == (
        (-2, 1), (-2, 2), (None, None), (-2, 1)
    )
    assert engine.apply(()) == ()
```

- **Whole** retains the input in O(1) time and extra space. It takes the
  minimum of each nonempty slice and uses bounded `tuple.index` to find its
  first occurrence. An interval of length L costs O(1 + L) time and scratch
  space.
- **Basic** stores the same answer for every complete block of 64 elements.
  Construction takes O(N) time and O(1 + N/64) extra space. The smallest
  stored pair among the covered blocks wins by value, then by index. A tied
  prefix takes priority over that pair. A suffix must be strictly smaller to
  win. Without a complete block, the direct scan covers at most 126 items.
  For K complete blocks, time and scratch space are O(64 + K) per interval
  because the block slice is copied and scanned.

Both retain the original tuple and build an O(Q) reply for Q intervals.
Neither caches requests. Long intervals still require linear work and
temporary slices, so available memory limits input size.

Run `python3 -B check.py` from this directory to compare both implementations
with an independent index scan on boundary cases and seeds 1 and 2.
