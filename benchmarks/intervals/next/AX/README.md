# Sharing interval work from both ends

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
returns an independent evaluator for valid `query`, `repeat`, `replace` and
`clear` calls. It implements those operations directly. The base class is
accepted for interface compatibility. Validation of invalid calls, callback
reentry and cache diagnostics are outside this implementation.

## Two reusable halves

Divide the array into tiles of size max(1, width // 4). For a range longer
than two tiles, find the highest bit where the first and last covered tile
numbers differ. Clearing that bit's lower bits in the last number gives a
cut strictly inside the request. Nearby endpoints often pick the same cut.
For example, with 16-item tiles, [99, 178) and [97, 181) both split at 128.

Each cut has two independent stores. The first visit can scan each half
directly. Subsequent requests can reuse either side.

* On the left, store suffixes ending at the cut, keyed by start and
  incoming state. Walk forward to a known suffix or to the cut. Save the
  steps and fold them back in their original order. A previous left
  endpoint inside a tile is an extra place to check for a known suffix.
* On the right, the state delivered by the left selects a prefix table.
  An exact end can be reused. A small outward move appends just the extra
  items. For other misses, extend aligned prefixes as needed and scan the
  final partial tile. Different cuts can share full tile transitions.

Both walks use only forward scans at absolute offsets. A left extension
can change the state at the cut. Selecting the right table **after** the
left walk is essential. By the split law each cached pair is exact for
its span and entrance state. Joining the two contributions in order
therefore preserves the answer without an inverse or a commutative join.
The cache keys contain only integer coordinates and states.

For a common cut with one state, L distinct starts and R distinct ends
can serve up to L times R combinations. Once both sets of endpoints are
cached, a new combination needs one join and no scan until invalidation
or eviction. With multiple states the reuse condition also requires the
same incoming state on each side.

## Edits, full ranges and repetitions

Replacements commit in order. Only identical item references are skipped.
The first batch copies the tuple to a list. A changed tile loses its
transitions and the affected side of each ancestor cut. The other side
remains valid under its own incoming states. Dense edits discard range
summaries. Complete replies are discarded on changes.

Single-state full-array queries use one saved reply. After sparse edits
they use a balanced tree over width-sized blocks, so later changes retire
only affected leaf-to-root paths. A batch touching at least half the
blocks discards this tree. The next full query scans directly.

Repetition stores powers of two per index and incoming state. Each power
chains two equal-length visits at the same absolute index. A previous
end for that state is also usable when its remaining extension requires
fewer joins. A cold request uses at most S one-item scans and
O(S log(count + 1)) power entries for S states. A warm decomposition
uses at most O(log(count + 1)) lookups and joins. Editing an item retires
its repetition store. Clearing retains only the current data and settings.

## Costs and limits

With T tiles, a cold interval can scan every requested item and create
O(T) summaries. Sparse edits visit O(log(T + 1)) cuts per affected tile,
plus the cost of releasing discarded entries. A whole side can be lost
even for one edit. Exact interval replies are bounded at 64. Range and
power stores reset separately after their counters exceed max(4096, 8T)
and max(4096, 63S). Counters conservatively retain charges for invalidated
entries. Contribution sizes, join costs, tuple copies and dictionary
operations matter. Large materialized outputs can dominate storage.

Run `python3 -B check.py path/to/interval.py`. It checks ordered opaque
results, state transitions, offset-sensitive scans, edits, cache resets,
large counts and retained replies. It also counts scanner calls, positions
passed to the scanner and joins. These counts exclude all indexing work.

The sum diagnostic uses 4099 items and width 64. Each cell lists scans,
positions and joins, in that order.

| Stream | Queries | Original | Two halves |
| --- | ---: | ---: | ---: |
| All pairs of 16 nearby starts and 16 ends | 256 | 504 / 10304 / 1057 | 52 / 1060 / 305 |
| Expand each end by one item per request | 96 | 198 / 6048 / 385 | 192 / 638 / 286 |
| Disjoint ranges of 64 items | 64 | 64 / 4096 / 0 | 128 / 4096 / 64 |

The last case pays for two cold sides without any later reuse. Often
changing cuts or entering states can also leave little work to share.
