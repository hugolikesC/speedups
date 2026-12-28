# Online range minima with adaptive indexing

`make(spec)` takes an immutable tuple of 1 to 2³¹ integers in
[−10⁹, 10⁹]. Each `apply` takes a tuple of half-open intervals with
`0 <= left <= right <= len(spec)`. It returns the minimum and its first
absolute index for each interval, in order. Empty intervals yield
`(None, None)`. An empty request yields `()`.

```python
from engine import make

lookup = make((7, -3, 5, -3))
assert lookup.apply(((0, 4), (2, 4), (1, 1))) == ((-3, 1), (-3, 3), (None, None))
assert lookup.apply(((1, 4), (1, 4))) == ((-3, 1), (-3, 1))
```

## When to build

Construction keeps a reference to the input. A per-engine dictionary caches
2,048 exact interval answers and clears on the next miss. Widths up to 32
use direct comparisons or a slice minimum followed by a bounded tuple search.
For wider misses before global indexing, the latest wide scan also answers
any contained interval that retains its winner.

An unresolved width `w > 32` contributes `w - 32` toward indexing. When
the sum reaches the array length N, build the global index, drop local
indexes and use the global one for the triggering interval.

For N ≥ 8,192, widths 33 through 2,048 can also use a local index. Round
the left endpoint down to a multiple of 2,048. The next 4,096 positions
from that base, clipped at N, contain the interval. Each such window earns
the same credit as the global index on its own unresolved misses and builds
when credit reaches its length. Local hits pay nothing. Global construction
takes priority if both thresholds are reached together.

## How an index answers

Each aligned block of 32 stores the least `(value, index)` pair. A sparse
table combines consecutive blocks at power-of-two lengths. Two overlapping
spans of the largest fitting length cover any run of blocks. Taking their
lexicographic minimum preserves the first occurrence even in the overlap.

First include both end blocks in full. If the winner is inside the query,
it is exact. If the leftmost queried value ties that minimum, it wins.
Otherwise take the interior minimum and check the end blocks. A whole
block's pair is a lower bound for any part of it. Only a competitive block
with an excluded winner needs a clipped scan. Cache these suffixes by left
endpoint and prefixes by right endpoint. All indexes use the same block
boundaries, so these answers survive promotion.

## Bounds and limitations

For Q intervals, the widths of unindexed scans sum to at most 32Q + N,
since each position beyond the first 32 consumes credit. Each
unit of credit goes to at most one local window, so all local indexes
combined cover less than N positions counting overlaps. The global index
can rebuild those positions. With B = ceil(N/32), total expected work is
O(Q + N + B log(B+1)) using ordinary dictionary lookup costs. An indexed
query checks at most two clipped blocks. Storage is O(N + B log(B+1))
plus the current reply. Each endpoint has at most one cached answer per
direction.

The thresholds are heuristics. A stream can stop just after a build, and
a single call can bear the full construction cost. Very large arrays and
tables require sufficient memory. Run `python3 -B check.py` from this
directory with Python 3.10 or later to replay the differential checks.
