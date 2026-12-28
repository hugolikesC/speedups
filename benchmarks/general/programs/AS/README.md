# Incremental byte views of editable records

An editor, chart or preview may need overlapping ranges from the same records,
with one display setting shared by every row. Cache one byte of output and a
separate dirty byte per row in each requested view. A range search over the
dirty bytes locates work without consulting each old record in Python.

## Interface

`cases(seed)` supplies four immutable jobs. Pass any job to `direct`, `strong`
or `optimized`. The job is `(kind, initial_rows, requests)`. Each request
`(mode, edits, lo, hi)` first applies the ordered pairs `(start, patch)`.
A patch overwrites exactly its length of consecutive rows, with later writes
winning. Then return a byte per row in increasing order over `[lo, hi)`.
The job result is a tuple of all such byte strings, including empty replies.
All containers in the input are tuples except the tag and individual records.
Indices and ranges must be in bounds. An empty range still commits edits.

| Kind | One row | Mode 0 | Mode 1 |
| --- | --- | --- | --- |
| `copy` | Up to 255 ASCII letters and spaces as bytes | Word count | Letter count |
| `levels` | A nonempty byte string of sensor readings | Minimum | Maximum |
| `bitmap` | A nonnegative scanline mask of at most 255 bits | Set bits | Width through highest set bit, zero for empty |

The fourth job replaces the entire bitmap before each preview. The two
bitmap jobs use exactly the same operation tag.

```python
from trial import optimized

job = ("bitmap", (5, 0, 8), (
    (0, (), 0, 3),
    (1, ((1, (3,)),), 0, 2),
    (0, (), 1, 3),
))
assert optimized(job) == (bytes([2, 0, 1]), bytes([3, 2]), bytes([2, 1]))
```

## Algorithms and costs

* Direct maps the chosen function over the requested slice using built-ins.
* Strong keeps independently reusable 32-row pages for each mode. It
  invalidates intersecting pages on a write, rebuilds missing pages on demand
  and joins and crops the requested pages. It can serve clean ranges with
  no Python loop over the individual rows.
* Optimized marks the exact written ranges in every live view. New views
  start entirely dirty. Native byte searches alternate between finding a
  dirty byte and finding the next clean byte. This yields maximal runs of
  requested dirty rows. Evaluate singletons directly and use a bulk map
  for longer runs. Separate marks allow every possible byte value,
  including 0 and 255, in answers.

A clean byte depends only on its own unchanged row and fixed mode. Writes
mark every affected view before any reply, and repairs clear only marks
whose bytes were recomputed. A given position and mode is evaluated once
at its first request and once at the first request following any intervening
writes. This includes writes that restore an old value. Replies are
immutable copies.

All methods copy N starting row references and pay for each patch and
returned byte. With M live views (at most two), a length-P patch marks MP
bytes in the optimized method. Initializing a view allocates two N-byte
arrays. A length-R request does O(R) native searching and copying plus the
cost of evaluating repaired rows. For K dirty runs, at most 2K + 1 searches
advance monotonically, with one Python loop iteration per run.
The page control uses up to N cached result bytes per mode plus page
metadata and may recompute surrounding rows. Both methods include setup,
recovery of stale entries and final materialization within each call.

These methods require fixed row positions and deterministic independent
byte-valued transforms. A running total violates the dependency assumption.
Full replacement leaves no earlier work to reuse. Direct evaluation also
avoids cache overhead for one-off views. Alternating dirty and clean rows
can force a separate search and Python iteration for every other row.

Run `python3 -B check.py` here with Python 3.10 or newer. The checks compare
every reply with an independent oracle and count row evaluations separately
using temporary test wrappers. A separate set-based replay verifies the
optimized counts. Counts exclude native copying and bookkeeping and do
not measure execution speed.
