# Reusing cycles and repairing changed interval summaries

`candidate.make(base, items, scan, join, identity, width=128, states=1)` takes the reference interval class as its first argument. Use keyword arguments for width and state count. Each instance supports `query`, `repeat`, `replace` and `clear` on valid inputs. Scans must be deterministic, and splitting a scan must give the same outgoing state and ordered contribution as joining its two parts. The code assumes immutable items and contributions, associative joins with a two-sided identity, and sequential calls. It omits validation and cache diagnostics.

## Repeated items

At one position, each incoming state has exactly one successor. Walk that path until a state repeats, a known path is reached or the request ends. Keep the transition result per state. The first repeated state is a cycle anchor. Store the contribution from each visited state to the anchor, the proper prefixes of the cycle from the anchor, and one growing list of powers of the full cycle. Different starting points on the same cycle can share those powers.

Each reply joins the path to the anchor, complete laps and the remaining prefix in order. A request ending before the anchor follows individual edges. For example, starting at B on the cycle A, B, C with anchor A, seven visits give BC, then ABC, then AB. Only complete laps can be doubled together.

For a discovered path of s states and count m, a cold request takes O(s + log m) operations for compact summaries. Up to eight steps can run directly. A cold path with less than two complete laps defers building the prefix and suffix products. Paths beyond 256 states or steps to the anchor use the supplied binary evaluator to limit eager products. It can reuse observed single steps at the same position and incoming state. Its worst case is O(S log m) for S possible states.

The position cache uses least recently used eviction, charging one unit per observed state and reserving 63 units per cycle. Its budget is the larger of 16,384 and 64S. These units bound entry counts. Large contributions can still be expensive.

## Editable intervals

Single-state scans keep only contributions in flat lists indexed by level and block. Adjacent children combine from left to right. A clipped last child passes through unchanged. Queries use separate left and right accumulators so an ordered join works even when the two sides are discovered in opposite directions.

The first eligible misses scan directly. After their combined lengths reach half the input, the next eligible miss allocates empty slots. Effective block width is at least the supplied width and large enough to cap the tree at 8,192 leaves. Intervals shorter than two blocks bypass tree construction. A separate whole-range reply and up to 256 partial replies can be reused. Multi-state range queries use the supplied evaluator, constructed on demand.

Edits commit in order and retire affected position caches and exact range replies. A set coalesces dirty blocks. With a complete tree and another whole-range request, repair touched paths bottom up. If a callback returns the same immutable object, that input to its parent is unchanged. Stop propagation on that path. Partial queries invalidate paths lazily instead. Touching at least half the blocks retires the tree. Clearing drops all summaries and retains the current items.

For B blocks the lists use O(B) slots. A warm query needs at most two edge scans and O(log B) nodes. A cold one can scan its entire range. Sparse repairs rescan one leaf per dirty block and visit at most one path per such block. Clearing or evicting summaries also costs their release. Large inputs with narrow hot regions can suffer from the width cap. Stateful fallback after an edit can require a second copy of the item references.

## Checks

Run `python3 -B check.py /path/to/interval.py` with Python 3.10 or later. The checks compare ordered replies, opaque values, offsets, clipped ranges, edits, independent instances, saved answers and large counts.

For a 37-state cycle repeated 2⁶³ − 1 times, both engines scanned 37 singletons. The reference made 2,228 joins and the candidate made 160. In a warmed 512-item reduction with width eight, changing one item without changing the winning object cost both engines eight scanned positions. The reference made six joins and the candidate made zero.

Building products can also lose. After one nine-step lap of a nine-state cycle, a second lap starting one position later needed 15 candidate joins versus eight reference joins. Both made zero new scans. These counts omit indexing, allocation and callback-specific costs.
