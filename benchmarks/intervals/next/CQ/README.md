# Ordered reductions through shared cycle anchors

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
builds an independent engine for valid interval calls. It accepts the base
class for compatibility. The implementation needs only the supplied data,
callbacks and dimensions. Scans must obey the split law, and joins must
be associative with a two-sided identity. Neither values nor contributions
need a comparison or hash operation.

## Repeat one position

A singleton scan at a fixed index defines a directed graph. Each state has
one successor and an ordered contribution. Walk from the requested entry
until the requested count runs out, a known route is reached, or a state
recurs. The first recurrence identifies a cycle and selects its anchor.

Cache prefixes of one complete lap from this anchor. Fold the path into
the anchor backwards by **prepending** each contribution. Another entry
phase can connect to the same anchor later. All phases then share one
ladder of powers of the complete lap. The answer consists of the path to
the anchor, whole laps by binary exponentiation and one prefix. For a
cycle A → B → C → A anchored at A, nine steps from B contribute
BC, ABC, ABC, A in order and finish at B. This decomposition requires
neither cancellation nor commutation.

A request ending before its anchor can follow the cached edges. For walks
of up to eight steps, discovery is optional and the code uses existing
routes or steps directly. Each index retains the latest unfinished path
with its seen states and ordered prefixes. This lets a growing request
from that entry continue discovery.

With S states and count n, a cold long run takes at most min(S, n)
singleton scans and O(min(S, n) + log(n + 1)) path and join work. Once
the entry has a route and reaches the anchor, only O(log(n + 1)) work
is needed. This is sublinear for huge n at fixed S. A previously unseen
path of n distinct states can require all n scans.

## Ranges and edits

Whole-array and stateful queries use a balanced tree over fixed-width
blocks with a clipped final block. Each node keeps its last incoming
state and reply. An unchanged matching node can replace its entire
subtree by the split law. A cold scan can visit all requested items.
A changed block invalidates its ancestors. Sparse edits walk one path
per touched block and edits touching at least half the blocks clear
the tree.

For other single-state ranges, a tile has max(16, width // 4) items.
After uncached requests of at least two tiles total twice the array
length, build a disjoint sparse table on the complete tiles. The highest
differing bit of the endpoint tile indices selects a midpoint. Its left
suffix and right prefix cover the interior exactly once. With B complete
tiles, construction scans up to the array length and uses O(B log(B + 1))
summary slots and joins. A warm lookup uses at most three joins and two
partial scans. Short ranges scan directly. An edit discards the table,
so repeated rebuilding or alternating incoming states can be costly.

Replacements run in order. The first nonempty batch copies the backing
tuple to a list. Changed positions lose their graphs. Exact reply caches
hold at most 128 ranges and 2,048 runs and reset on changes. If the graph
edge count exceeds max(4,096, S), only the current graph survives. Each
cycle keeps at most 63 powers and 16 recent lap products. Clearing drops
all summaries while retaining the current data. These bounds count
entries. Large contributions can dominate storage, joining and cleanup.

## Checks

Run `python3 -B check.py /path/to/interval.py` with a reviewed reference
file. The tests compare complete results with direct replay or an
independent formula for ordered first moments. They also count callback
calls from cold starts on synthetic cycles.

| Cycle size | Requests | Singleton scans per engine | Reference joins | Candidate joins |
|---|---|---:|---:|---:|
| 127 | One run of 2^45 steps | 127 | 4,953 | 170 |
| 31 | Four lengths from each of 31 starts | 31 | 3,906 | 365 |
| 127 | Lengths 32 through 63 from zero | 63 | 137 | 62 |
| 127 | Length 32 from starts 0 through 31 | 63 | 258 | 992 |

The last case changes entry before a cycle is found. It keeps rebuilding
the unfinished prefix. Counts exclude Python dispatch, graph allocation,
dictionary work and reclamation. They do not determine elapsed time.
