# Delaying interval indexes until work repeats

`candidate.make` takes the original interval class, an immutable item
tuple, the scan and ordered join callbacks, their identity, and optional
width and state count. It implements the four trusted operations
`query`, `repeat`, `replace` and `clear`. Inputs must already be valid.
Scans must obey the split law, including absolute offsets and the incoming
state. Joins must be associative with the given identity. Callbacks must
be pure, with immutable values and no reentry. No item or contribution
is used as a dictionary key.

Construction retains the supplied tuple and allocates constant-size
bookkeeping. An empty range or zero count returns the incoming state and
identity. The first edit copies the items. A clear drops the indexes and
admission history while retaining the current items.

## From cold scans to shared work

* **Partial ranges, one state.** Keep at most 128 exact answers. For
  misses spanning at least two blocks, accumulate requested length and
  track the smallest enclosing interval on the current snapshot. Start
  indexing when this length sum exceeds 1.25 times the enclosing length.
  This proves some overlap but cannot predict the next request. Keep the
  supplied block width for aligned traffic. Halve it, rounding down to at
  least one, if the observed endpoints include an unaligned boundary.
* **Whole array, one state.** Answer the first query by scanning once.
  Reuse its pair until an edit. The next full query after sparse edits
  builds a bottom-up tree and reads the whole array again. Later edits
  mark blocks. On demand, refresh changed leaves and combine affected
  parents once per level. If a callback returns the very same immutable
  contribution as before, propagation from that node stops. Distinct
  objects always propagate even if they happen to represent equal values.
* **Multiple states.** A range may need different answers at every
  incoming state. Short ranges scan directly. Long ones lazily construct
  the supplied base evaluator on the current snapshot, including a new
  tuple copy if the data have been edited.
* **Repetitions, any state count.** Index on position, incoming state and
  requested length. Split a miss at the largest power of two strictly
  below its length. The left result supplies the right state. The leaf
  always scans the same item at its original offset. Store powers, exact
  requests and incidental remainders of at most 16. A repeated composite
  length then needs no joins on a hit.

For partial ranges the index is a lazy disjoint sparse table. Let a and b
be the first and last complete block numbers. For a < b, the highest bit
where they differ defines a split between them. Grow a suffix table to
the left of that split and a prefix table to the right only as far as
requested. Prepend on the left and append on the right. A warm interior
takes one join of adjacent, disjoint folds. Scan partial boundaries with
their own offsets and join them in order. With fewer than two full blocks,
scan directly. The split law justifies these groupings without assuming
commutativity or an inverse.

## Retirement and costs

Apply edits in order. Small batches can skip identical objects, retire
the changed positions' repetitions, and discard snapshot-specific ranges
on change. Retire the whole-array tree when at least half its blocks are
dirty. A batch with at least one entry per four source positions drops all
indexes before writing, even if it contains duplicates.

With B blocks, the full tree takes O(B) entries and at most one path of
O(log B) joins per changed block. The static index saves leaf scans and
drops its split tables after exceeding the larger of 256 or eight entries
per effective block. An individual growth can add O(B) entries. Repeating
c positive steps with S states needs at most S leaf scans and O(S log(c+1))
work on a cold cache. The engine clears its repetition index after more
than max(16384, 4B, 63S) insertions since reset, including retired entries.
The limit is checked at the end of a miss. A single call can add up to
63S powers and 63 other lengths. These bounds count summaries. Callback
costs, tuple slices, contribution sizes and releasing indexes are additional.

## Reproducing the work counts

Run `python3 -B check.py /path/to/interval.py` with the trusted original
source. The checks include noncommuting affine transformations, unhashable
values, duplicated edits, a signed sum for the maximum count, retained
answers and a separate chronological oracle for short requests.

The diagnostic uses 2,048 items, width 16 and a left-biased maximum.
Each triple counts scan calls, input positions submitted and join calls.
Startup includes the first two requests for ranges and full reductions,
or the first repetition. The other columns cover the next 40 requests.

| Traffic | Original startup | Candidate startup | Original next 40 | Candidate next 40 |
| --- | --- | --- | --- | --- |
| Aligned ranges | 128, 4064, 127 | 128, 4064, 126 | 0, 0, 280 | 0, 0, 40 |
| Unaligned ranges | 129, 4058, 127 | 256, 4058, 254 | 76, 608, 330 | 70, 280, 110 |
| Sparse edits | 129, 4096, 127 | 129, 4096, 127 | 40, 640, 280 | 40, 640, 40 |
| Length 45 at one position | 1, 1, 8 | 1, 1, 8 | 0, 0, 120 | 0, 0, 0 |

The edit example keeps the same winning sibling. The range examples
reuse the same split. Other traffic can lose the benefit. In a separate
case ending after two overlapping ranges, both submitted 3,072 items.
The original used two calls and no joins. The candidate used 97 calls
and 95 joins. Frequent edits, changing split points, cheap native scans
and large summaries can all make indexing unattractive. The counters
exclude dispatch, indexing, allocation and cleanup.
