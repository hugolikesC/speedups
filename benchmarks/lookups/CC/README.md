# Leftmost minima with a blocked sparse table

`engine.make(spec)` accepts an immutable tuple of 1 to 2³¹ integers in
[−10⁹, 10⁹]. Pass `apply` a tuple of half-open intervals with
`0 <= left <= right <= len(spec)`. The reply preserves order and duplicates.
Each pair gives the minimum and its first zero-based index in the original
tuple. Empty intervals give `(None, None)`. An empty request gives `()`.

```python
from engine import make

table = make((8, -2, 5, -2, 3))
assert table.apply(((0, 5), (2, 5), (3, 3))) == ((-2, 1), (-2, 3), (None, None))
```

## Construction and lookup

Split the tuple into blocks of 32, keeping the final partial block. For each
block, find the minimum and its first index by a bounded search. The base row
stores these pairs. Each higher row doubles the window width in blocks by
choosing between adjacent half-windows, reusing the earlier pair on a tie.
Only the block winners need their own pairs.

For a span of `m` blocks, take the largest power of two no greater than `m`.
Two windows of that width, aligned to opposite ends, cover the span. If
their minima tie, the earlier window contains the first occurrence, even
when the windows overlap.

An interval of at most 32 items is handled directly. For longer intervals,
first look up all blocks touched. If their winner lies inside the interval,
it is still the first minimum there. If the leftmost requested item ties
that value, it wins. Otherwise search the two clipped ends and look up the
complete blocks between them, comparing pairs lexicographically. With only
two blocks touched, search the requested slice directly.

## Costs and limits

For `n` items and `b = ceil(n / 32)` blocks, setup takes
`O(n + b log b)` time and `O(b log(b + 1))` extra space. Each engine keeps a
reference to the input. Large inputs must fit in memory with their table.
Each interval reads at most four table entries. The slices searched for
a minimum and its first index span at most 64 positions combined, so
retrieval is worst-case `O(1)` per interval. A batch of
`q` intervals uses `O(q)` output space. Clipped winners require extra work,
and setup is paid even for a single request. No requests are cached.

Run `python3 -B check.py` from this directory with CPython 3.10 or later.
The checks compare against a direct scan on boundary cases and seeded data
and verify that replies survive interleaved calls and engine deletion.
