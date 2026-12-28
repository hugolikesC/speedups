# Operations log windows

`cases(seed)["ops-log-windows"]` returns a frozen tuple of 3,584–4,096
latency margins and a list of 77 requests. Each margin is the latency
budget minus elapsed time in milliseconds for one operation, oldest first.
Negative values indicate overruns. Runs of similar load have integer jitter.
A three-operation incident ties for the worst margin.

Each active request mixes seven standard trailing windows with six to
twelve windows starting at sampled operations. One historical probe ends
before the last operation. Some requests repeat a window or include an
empty interval. One request is empty. A local `Random(seed)` supplies
all choices through `random()`.

`special(spec).apply(request)` accepts a tuple of half-open ranges
`(left, right)` with `0 <= left <= right <= len(spec)`. It returns a tuple
in request order, preserving duplicates. Each answer gives the smallest
margin and its first absolute zero-based index, or `(None, None)` for an
empty range.

```python
from workload import special

log = special((5, -2, -2, 4, -7))
assert log.apply(((1, 5), (0, 4), (2, 4), (5, 5))) == (
    (-7, 4), (-2, 1), (-2, 2), (None, None)
)
```

A reverse scan records the answer at every suffix start, replacing the
winner on equality so the earlier index wins. A historical range can reuse
that answer if its index precedes the excluded right endpoint. Otherwise
the engine compares precomputed minima of whole blocks and scans the two
partial edges, or scans the range if it contains no whole block. Each scan
uses a bounded first-occurrence search. Lexicographic comparison of
`(margin, index)` breaks ties across blocks.

For a nonempty log of length N, construction takes O(N) time and space.
Block width is a power of two within a factor of two of √N. Suffix and
empty queries take O(1) each. A historical query can take O(√N) time and
temporary slice space. Returning Q answers takes O(Q) output space.
The index assumes a fixed snapshot and must be rebuilt for a changed log.

Run `python3 -B check.py` in this directory with CPython 3.10 or later.
