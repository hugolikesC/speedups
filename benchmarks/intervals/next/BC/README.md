# Interval folds with reusable gaps between edits

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
constructs an independent engine for trusted inputs. The implementation
uses the callback laws directly and does not instantiate the supplied
class. Calls are sequential. Items and contributions are opaque and
immutable. Scans must compose exactly across any split with the correct
absolute offsets, and joins must be associative with a two-sided identity.

## Reading from both boundaries

A lazy binary tree stores a scan result and its incoming state for each
visited node. Leaves cover blocks of the requested width, including a
possibly shorter last block. For a partial query, peel aligned nodes from
both ends and stack the ones on the right. Evaluate the left edge, left
nodes, stacked nodes in reverse discovery order and right edge. This
preserves chronological state transitions and noncommuting joins. Short
ranges go directly to the scanner. Up to 64 exact replies are retained.

A batch applies replacements in order, ignoring only identical objects.
The first edit batch copies the tuple into a list. Changed leaves lose
their paths to the root, all exact replies expire and edited positions
lose their repetition caches. Each stored parent required both present
children, so invalidation can stop at a missing node. After a batch
touching at least half the blocks, discard the tree and scan whole-array
misses directly until the next change.

## Repeated whole-array requests

For arrays of at least five blocks, two successive batches changing the
same one or two blocks establish edit windows. Each window spans the first
through last changed position of a block. If those limits moved, use that
entire block. The next full read computes the gaps before, between and
after the windows, saving each result with its actual incoming state.

For example, with edits repeatedly at positions 7 and 4085 in a 4099-item
array, the two single-item windows leave three unchanged gaps. A full read
then needs two one-item scans and four joins when the gap states match.
An edit outside either window invalidates the partition. Ordinary subrange
queries always use the current data and the independently maintained tree.

On a state change, rescan or recompose the affected gap before proceeding.
An unchanged gap with the same entering state has exactly its stored result
by determinism. Applying this fact from left to right proves correctness
without an inverse, a contribution comparison or a reverse scanner.

## Repeating one position

Follow the trajectory of incoming states at the original offset. A repeated
state identifies a transient prefix followed by a cycle. Save prefix results
and rebuild the cycle's own prefixes from its individual transitions, since
the transient contribution cannot generally be removed. Join the transient,
binary powers of complete cycles and the final partial cycle, in order.
The state after each complete cycle is the same cycle entry.

For count C and S states a cold call needs O(min(C, S) + log(C + 1))
transition and join work. Before a repeated state appears the trajectory
may require C individual steps. Storage is bounded to 32 positions with
at most S one-step entries, four trajectories and 32 exact replies each.
Each trajectory holds O(S + 63) entries. Clearing releases all cached
summaries and history, preserving the current items.

## Costs and checks

With B blocks, the tree stores O(B) entries. A cold full query can read all
items and use B scans. A cached range can use O(log(B + 1)) nodes and two
partial scans. For d distinct changed blocks, invalidation visits at most
O(d log(B + 1)) nodes after reading the edits. Repeated edits within the
windows encounter already absent paths. With stable gap states, whole
reads then need only the window items and at most four joins. Entry counts
exclude payload sizes, callback costs and the cost of releasing old objects.
Changing incoming states, dispersed edits or a single cold read can make
the extra indexing and cache checks wasteful.

Run `python3 -B check.py path/to/interval.py` with Python 3.10 or later.
The checks use ordered traces, opaque values, duplicate edits, empty and
clipped ranges, retained answers, eviction, and an independent calculation
for large repeats. They count calls to scan and join and positions supplied
to scan, including initial construction.

The sum check uses 4099 items, width 64, one initial whole query and
one whole query after each batch. Each cell lists scans, positions and
joins, in that order.

| Pattern | Queries | Reference | Candidate |
| --- | ---: | --- | --- |
| Initial read only | 1 | 1, 4099, 0 | 65, 4099, 64 |
| Two fixed positions | 33 | 128, 12166, 436 | 133, 4418, 211 |
| One moving position | 33 | 97, 10182, 281 | 97, 6147, 288 |

For one repetition of count 2⁴⁵ + 13 on a 31-state cycle, both engines
made 31 one-step scans. The reference made 1274 joins and the candidate
made 79. These counts do not include dictionary operations or allocations.
