# Transform overlapping ranges once

A batch of users wants slices of the same transformed data. Exact request
caching misses overlaps between different ranges. Processing the entire
extent can include large gaps. The experiment groups overlapping ranges,
transforms each group once and returns all requested slices in input order.

## Inputs and outputs

`direct`, `strong` and `optimized` take one immutable tuple
`(operation, source, argument, windows)`. Each window is a half-open pair
`(a, b)` with `0 <= a <= b <= len(source)`. The complete batch is available
up front. The answer is a tuple with one result per window, including empty
windows and repeats.

| Operation | Source and argument | Result for a window |
|---|---|---|
| `rgb` | Indexed pixels as bytes and a tuple of 256 three-byte colors | Concatenated RGB bytes |
| `sales` | Tuple of `(number, quantity, unit_cents, void)` records and `None` | CSV bytes with number, quantity and line total in cents, one newline per nonvoid record |
| `rises` | Signal bytes and an integer threshold | Tuple of absolute indices where the signal moves from below the threshold to at least it |
| `upper` | Text bytes and `None` | ASCII uppercased bytes |

The three-field form `(source_bytes, codebook, windows)` also accepts a tuple
of 256 arbitrary byte strings. Each input byte expands to its entry, which
can be empty.

For crossings, index zero never qualifies. The predecessor of a window's
first sample comes from the original signal, even outside the window.

```python
from trial import direct, strong, optimized

job = ("rises", bytes((2, 5, 4, 6)), 5, ((1, 4), (3, 4), (1, 2), (4, 4)))
assert direct(job) == strong(job) == optimized(job) == ((1, 3), (3,), (1,), ())
```

## Comparison

- `direct` renders each request separately.
- `strong` deduplicates requests and chooses the smaller source workload
  between rendering distinct ranges separately and indexing their entire
  bounding interval once.
- `optimized` sorts the distinct ranges and sweeps them in start order.
  A range beginning before the current end extends the group if needed.
  At a gap or touching endpoint the group is complete. Isolated requests
  render directly. Each other group uses the same index as the strong control.

A group stores a single contiguous result. Source boundaries map to result
boundaries by fixed stride for RGB and text, by cumulative emitted lengths
for CSV and codebook expansion, or by binary search in sorted crossing
positions. This works because a record's result is independent of where the
request starts. A stateful transform that resets at each start needs a
different method.

For Q requests and D distinct ranges, planning takes expected O(Q) dictionary
work and O(D log D) sorting. The sweep processes the union of source ranges.
Crossings also inspect the predecessor at a group's left edge and take two
binary searches per projected range. All methods materialize full results.
Packing can add a temporary copy before slicing. Apart from replies, storage
covers O(D) request entries and the largest active group and its index.
A single dense group leaves little opportunity over the strong control.
Short disjoint requests pay for ordering without eliminating source work.

## Replay

Run `python3 -B check.py` from this directory with Python 3.10 or later.
The first three generated jobs use shuffled requests near three locations.
The adverse job has disjoint text fields. Checks compare complete answers
with a separate implementation, exercise additional interval combinations
and print source positions covered by each approach. These counts exclude
sorting, indexing, predecessor reads and output copies.
