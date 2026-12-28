# Reuse partial results across overlapping ranges

A batch asks independent questions about an immutable byte buffer. Adjacent
requests often cover the same passage, accounting period or sensor event
without having identical endpoints. Cache partial answers at the requested
endpoints and reuse them across the batch. Tokens can change or repeat.

Each job is `(operation, data, config, queries)`. A query is an integer
token and valid half-open bounds `(token, lo, hi)`. Every method returns a
tuple of `(token, answer)` pairs in input order. Empty ranges yield zero.

| Operation | Data and configuration | Answer |
|---|---|---|
| stock | Each byte x changes inventory by x − 128. Config is None. | Smallest opening balance that prevents a negative stock level |
| width | Bytes are glyph IDs. Config is a tuple of byte rows giving the pixel advance for each preceding and current glyph. Row zero starts a line. | Width of a separately rendered span with pair kerning |
| rise | Bytes are temperature readings in a common unit. Config is None. | Largest positive increase from an earlier to a later reading, or zero |

```python
from trial import direct, strong, optimized

job = ("stock", bytes([124, 130, 127, 132, 125]), None,
       ((90, 0, 3), (41, 1, 4), (90, 2, 5)))
assert direct(job) == strong(job) == optimized(job) == ((90, 4), (41, 0), (90, 1))
```

## Implementations

Direct scans each requested slice. Strong caches summaries of aligned
64-byte tiles on demand for the job, handles partial edges separately and
scans short requests directly. It can reuse tiles across distant requests.

Optimized groups at most 64 consecutive queries while they share a byte.
Groups smaller than three use scans. For each larger group, take the
greatest start as the pivot. Sweep starts outward in descending order,
prepending newly encountered bytes to a running summary. Save each left
summary in its output slot. Sweep ends in ascending order, appending gaps
and joining each right summary to its saved left. Drop the group state.
The example uses pivot 2 and covers five distinct bytes in the sweeps.

The joins preserve concatenation order. Stock tracks net change and the
minimum required balance. The first part's net change offsets the second
part's requirement. Width keeps the first and last glyphs so a join can
replace the second part's standalone initial advance with the true pair
advance. Rise keeps both extrema and the best increase. A crossing increase
can use the left minimum and right maximum.

For q queries and L requested bytes including repetitions, direct costs
O(q + L). Strong scans each used full tile once plus all short slices and
edges, and visits each referenced tile per long query. It stores one entry
per used tile. A sweep group of g queries covering U distinct bytes costs
O(U + g log g) with O(g) temporary entries beyond output. Its byte slices
total U bytes. Different groups can revisit the same bytes. All preparation,
sorting, copying and result construction occur inside the methods.

This needs a fixed batch and constant-size, order-preserving summaries.
The first three fixtures query ranges around shared points. The adverse
fixture requests disjoint inventory periods, so group discovery adds work
without reuse. Narrow ranges and rapidly shifting windows may favor scans.

Run `python3 -B check.py` here with Python 3.10 or newer. It checks both
seeds, independent scalar references, short inputs, empty and duplicate
ranges, tile and group boundaries, input preservation and saved replies.
