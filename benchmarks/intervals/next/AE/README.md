# Reusing interval structure without reading values

The evaluator uses offsets, lengths, state numbers and edit positions. Only
the supplied scanner and associative join interpret items or contributions.
The usual split law, a two-sided identity and pure callbacks are required.
The implementation assumes valid, sequential calls. It skips a replacement
only on object identity. Replacing an integer by a distinct equal object can
therefore cause extra invalidation.

## Range queries

A growing prefix needs just a scan of the extension from the previous
outgoing state. A single-state scan also permits extension on the left.
After sparse edits to a recurring single-state range, build a flat reduction
tree relative to its exact left endpoint. Further edits rescan touched
blocks and combine their parents once per level. An identical contribution
object stops propagation. If more than half the blocks changed, use one
direct scan and discard the tree.

For other ranges spanning at least two block widths, the highest differing
bit of the endpoint block numbers selects a cut. The evaluator initially
scans directly, accumulating demand at that cut. It admits an index when
prior direct demand covers twice the new range length. Thus unrelated
one-off requests need no block index.

With one state, extend ordered summaries outward from the cut only as far
as requested. A warm query uses at most one join for its complete blocks
and two partial edge scans with their joins. Edits trim every affected
chain. If a cut loses more than twice its binary height in entries, switch
that cut to aligned binary segments. Stateful ranges use these segments
from admission, caching one incoming state per segment. Each right child
receives its left sibling's outgoing state. Editing a cached block removes
all containing segments, regardless of their cached state.

For B blocks, summaries take O(B log(B + 1)) entries in the worst case
across all cuts. Individual extension or invalidation can be linear in B.
A cold range can read every requested item. Alternating input states can
evict useful work. Tuple slices, conversions after edits, table probes,
maintenance and result allocation also cost work.

## Repeating a fixed position

Short runs of up to four steps can use individual memoized edges without
building a route. Longer runs follow deterministic transitions until the requested length,
a known route or a repeated state. That state anchors a cycle.
Record the contribution from each visited state to this anchor, all
prefixes of one lap, and powers of the **whole lap** by squaring. Every
state reaching that cycle shares the same powers. A long answer concatenates
its approach, whole laps and final prefix in exactly that order. A shorter
walk ending before the anchor follows cached steps.

For S possible states and a count m, a cold run takes at most min(S, m)
single-item scans and O(min(S, m) + log(m + 1)) other operations. A known
route reaching the anchor takes O(log(m + 1)) work. Counts are limited to
63 bits. The evaluator retains at most 32 positions, O(S) routes per
position and up to 63 powers and four recent lap products per cycle.
Replacing a position drops its graph. Exact interval and repetition caches
hold at most 1,024 and 2,048 replies respectively and clear on edits.
All bounds count entries or operations. Large opaque contributions can
make storage and joins expensive.

## Replaying the checks

Run `python3 -B check.py path/to/interval.py` on Python 3.10 or newer.
The checks include opaque ordered traces, sparse and dense replacements,
interleaved engines, null contributions and saved replies. The diagnostic
uses new instances for each row. Each triple counts scanner calls, items
given to scanners and calls to join, including index construction.

| Workload | Reference | Candidate |
|---|---:|---:|
| 17 long runs around a 17-state cycle | 17 / 17 / 2075 | 17 / 17 / 181 |
| 48 growing prefixes | 142 / 2056 / 401 | 48 / 814 / 47 |
| 48 ranges crossing one cut | 65 / 2048 / 357 | 66 / 3040 / 108 |
| 48 sparse revisions of one range | 202 / 3936 / 634 | 110 / 2740 / 338 |
| 48 moving ranges with distant edits | 148 / 2544 / 431 | 147 / 3424 / 189 |
| 48 moving ranges with central edits | 194 / 3280 / 615 | 192 / 4144 / 645 |

The cycle starts once at each state s with count 2⁶³ − 1 − s. The range
jobs use 1,024 items and width 16. The last case repeatedly changes the
center of the covered region, so the evaluator pays to build two kinds
of index. The extra items scanned and joins illustrate the risk of predicting
reuse from past requests. These counts omit Python dispatch, cache lookups
and cleanup. The relative costs of scans and joins depend on the caller.
