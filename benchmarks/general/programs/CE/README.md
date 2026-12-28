# An ordered index paid for by earlier scans

These jobs repeatedly need the first row with a given key at or after a
zero-based offset. The table stays fixed during one job. Each lookup can
depend on previous answers. All indexes are built and discarded within a call.

## Jobs and controls

Pass a tuple `(kind, rows, queries)` to `direct`, `strong` or `optimized`.
Rows and queries are tuples. Keys are exact strings or integers. All methods
return a tuple in processing order.

| Kind | Rows and requests | Full result | Strong control |
|---|---|---|---|
| dependencies | Package name and dependency tuple, queried by root names | Breadth-first (name, first row) pairs, once per name, −1 if missing | First declaration per name |
| picking | SKU and positive stock in expiry order, queried by (SKU, positive quantity) | Per order, the tuple of (lot row, units) picks and the unfilled quantity | Reverse stacks of lot positions by SKU |
| transcript | Word and timestamp, queried by (nonnegative row offset, words) | Earliest ordered subsequence of timestamps for each query, or an empty tuple on failure | Sorted occurrences per word with binary search |

The direct method scans forward from the requested offset. In particular,
picking resumes after the last lot for that SKU. All methods carry partial
lots forward and share the job logic. The strong controls index the entire
table. The fourth case uses the picking job with two absent SKUs.

## How much to index

Let F count rows already examined by ordinary scans, and B be the length
of the indexed prefix. Both start at zero. The index stores every position
in [0,B) in a sorted list for its key.

1. If the request starts inside that prefix, check its list. Use the first
   position directly if possible, or binary search for its successor.
2. On a miss starting below F, append positions from B toward F, stopping
   on the first eligible match. Positions before the requested offset still
   enter the index to keep it complete.
3. If needed, scan from the larger of the offset and F. Increase F only by
   the number of rows actually examined. A seek earns nothing for skipped
   rows. A request at or beyond the end returns immediately.

The three stages cover the search in order. A single deep miss can fund
a large index, but subsequent front hits build only the part they need.

For example, the first order below scans three lots without building an
index. The second order indexes only row zero. The final order takes the
remaining unit from that row and both units from row one.

```python
from trial import optimized

job = ("picking", (("a", 2), ("a", 2), ("b", 1)),
       (("b", 1), ("a", 1), ("a", 4)))
assert optimized(job) == ((((2, 1),), 0), (((0, 1),), 0),
                          (((0, 1), (1, 2)), 1))
```

## Costs and limits

With N rows and D row visits by direct search, **B ≤ F ≤ min(N,D)**.
Each ordinary scan is a suffix of a direct search and can add at most
N−F visits. Each indexed row is appended once. The total is F+B search
row visits plus B keyed list appends. The index retains B positions.
For Q lookups add O(Q) expected dictionary and control work plus O(log m)
for each binary search of an m-entry list. All methods also process the
job's graph, stock or word queries and materialize every reply.

The favorable cases exercise demand near the front of larger tables.
Two full misses can scan and then index all N rows. Eager indexing or
a simpler index that stores every row on first contact can win when much
of the table is reused. The visit bound excludes hashing, allocations,
binary searches and the shared application work.

Run `python3 -B check.py` here with CPython 3.10+. The checks compare
complete outputs, exercise short lookup histories with arbitrary offsets,
and report row counts and index operations for both seeds.
