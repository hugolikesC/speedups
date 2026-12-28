# Reuse the two ends of overlapping interval queries

For a stateless fold, split a long interval at a binary boundary. Save
the result from its left endpoint to the boundary and the result from
there to its right endpoint. A later request can use either result with
a different partner. For instance, at a stride of 32, ranges [35, 113)
and [37, 113) share the product from 64 to 113. A request for [37, 110)
can reuse the product from 37 to 64.

## How it works

`candidate.make` accepts the original class argument for compatibility
and implements the four operations independently. It assumes valid inputs,
immutable items and contributions, pure callbacks and the interval split
law. The constructor stores the input tuple without scanning it. Queries
use a bounded cache of 512 exact replies. Lengths up to two strides and the
first longer miss go directly to the scanner. A stride is one quarter of
the requested block width rounded down, with minimum one.

For steady single-state requests, wait for at least one stride of overlap
with a previously scanned range before starting the directional index.
The highest differing bit of the first and last included stride numbers
selects a level in a disjoint sparse table. At this level each position
determines its divider and its side uniquely. A dictionary keyed by the
included endpoint therefore suffices for both directions.

On a miss, walk toward the divider to the nearest cached aligned endpoint.
Extend the product back toward the requested endpoint, storing each
aligned answer on the way. Products on the left prepend new blocks and
those on the right append them. Only the outermost fragment can be partial.
Full stride scans are shared across levels. Every piece is adjacent and in
input order. No subtraction or duplicate coverage is needed.

Two warm endpoints take one join and expected constant dictionary work.
A cold range of length L may scan all L items and construct O(L / stride + 1)
entries. With M complete strides, the directional rows reset above
max(4096, 8(M+1)) entries. A reset pays for releasing those entries.

## Changes and state

Whole ranges, stateful folds and the first two longer indexed requests
after edits use a lazy binary tree of width-sized leaves. Each child hands
its outgoing state to the next. Repetitions cache powers of two separately
per item and incoming state, always using the original offset. A cold count
c needs O(S log(c+1)) node work for S states.

The first nonempty edit copies the input to a list. Changes discard exact
and directional answers, remove affected strides and powers, and invalidate
the edited leaves' paths. Changing at least half the blocks resets the
tree. The tree and power caches each reset above max(16384, 4B, 63S)
entries for B blocks. These bounds count summaries. Their byte sizes and
callback costs are application dependent. Clearing keeps the edited data.

## Checks and limits

Run `python3 -B check.py PATH_TO_INTERVAL_PY`. The checks include opaque
values, ordered traces, empty contributions, interleaved edits, clipped
leaves, saved answers and large counts. Each count below includes the
first query on a fresh 8,192-item sum with width 128. Each triple gives
scan calls, positions scanned and joins.

| Stream | Requests | Original | Candidate |
|---|---:|---:|---:|
| All pairs of 32 starts and 32 ends | 1024 | 2089 / 125312 / 5793 | 233 / 11745 / 1253 |
| Moving endpoints | 512 | 1035 / 69629 / 2634 | 1076 / 20733 / 1584 |
| Disjoint ranges | 8 | 8 / 6664 / 0 | 8 / 6664 / 0 |
| Two long overlapping ranges | 2 | 65 / 16224 / 63 | 255 / 16224 / 253 |

Both methods scan 5,313 positions on the first paired request. Building
the index for only two overlapping requests adds callbacks without saving
any positions. Moving endpoints also increase scan calls. These counts
omit dictionary work, slicing, allocation and disposal. Cheap scans, short
sessions, frequent invalidation or large contributions can favor simpler
methods.
