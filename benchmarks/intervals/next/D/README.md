# Short range reuse and shared cycles

Run `python3 -B check.py path/to/interval.py` on a trusted copy with Python 3.10 or newer. Use `candidate.make(Interval, items, scan, join, identity, width=128, states=1)` with trusted inputs. The implementation does not call the base class or reproduce its input validation. Each instance owns its data and all caches. The first nonempty edit batch copies the input tuple to a list. Clearing the engine preserves the current items.

## Range requests

A small exact cache includes short queries. Keys include both endpoints and the incoming state. After edits begin, queries of at most one block in length use separate buckets by starting block. If block j changes, only starts in j or j minus one can include that change. Discarding those two buckets preserves cached answers for distant short ranges. The global cache holds 512 answers. There are at most 16 local buckets of 32 answers each.

For single-state scans, a stream of larger misses can justify indexing. Once their total length exceeds the array length, a lazy disjoint sparse table uses blocks of a quarter of the supplied width, rounded down with a minimum of one. The highest differing bit of the first and last complete block indices selects a separating boundary. Extend a suffix toward the left and a prefix toward the right only as needed. Each extension adds one block in its original order. The two summaries cover the interior without overlap, so one join suffices after extension. Further lookups of those block endpoints need no traversal of the interior. Partial ends use the supplied scanner at their original offsets. A single complete block needs no interior join.

For B such blocks the worst case is O(B log(B + 1)) stored summaries. An edit discards this index. Whole-array reads after edits use a separate flat tournament for arrays at least two supplied blocks long. Updates mark leaves. The next full read rescans each marked leaf once and repairs shared parents once per level. Identical immutable objects stop propagation. This tree uses linear space in its block count. Range misses with multiple possible states always use the scanner directly.

## Repeating a position

The scanner defines a deterministic transition from each incoming state at that fixed offset. The first repeated state becomes a common starting point for a cycle. Store the ordered contribution to reach it, the partial lap results and powers of the complete lap. Different initial states reaching that cycle share its powers. Combine the path to the chosen starting point, complete laps and the last partial lap in that order. A shorter request ending before that starting point can follow individual edges.

For S states and count c, discovering a path visits at most min(S, c) distinct states. Whole laps need O(log(c + 1)) additional joins. Each join preserves the original left-to-right order. Up to 64 positions retain graphs, each with at most S transitions and 128 exact repeat answers. Each cycle has at most 63 powers and 32 cached lap products. Replacing an item discards its graph.

## Checked examples

Each entry gives item visits, scan calls and ordered joins. The array has 1,024 items and width 64. The overlap examples use 144 distinct ranges, first aligned to the smaller blocks and then shifted by three and seven items at the two ends.

| Workload | Original | Candidate |
| --- | ---: | ---: |
| Twelve 17-item ranges read five times | 1020, 60, 0 | 204, 12, 0 |
| Same ranges with edits at position 900 | 1020, 60, 0 | 204, 12, 0 |
| Overlapping ranges | 8576, 231, 681 | 1712, 60, 200 |
| Shifted overlapping ranges | 11328, 300, 723 | 4560, 345, 485 |
| One 97-state cycle repeated for 2⁴⁵ − 3 steps | 97, 97, 3849 | 97, 97, 250 |
| One edit and one full read | 1024, 1, 0 | 1024, 16, 15 |

These counts exclude Python dispatch, copying, allocation, cache maintenance and the size of each contribution. The shifted case needs more scan calls. A single edited full read pays for a tree with no reuse. Unique tiny requests, frequent index invalidation and long transient paths can also make direct evaluation preferable.
