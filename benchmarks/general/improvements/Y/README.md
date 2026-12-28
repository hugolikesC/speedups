# Advance one boundary when possible and queue sparse changes

A display wall, a group of players and an inventory system can all advance many independent states by one shared amount. The next deadline of a state tells us more than when to check it. For these rules it also tells us how to compute the next state cheaply, provided the sample falls before the following deadline.

For example, a player with scale 3 earns levels at 3, 9, 18 and 30 points. If the next deadline is 9 and a batch ends at 17, the only reward is level 2. Adding 9 to the deadline gives the next one. A batch ending exactly at 18 earns both levels 2 and 3 and needs the general calculation.

The same idea applies to scrolling a tiled map. Each layer has a tile width and an offset. A small pan may expose one new column at its next boundary. A larger pan can find the destination column by division. With many layers and few crossings, a deadline queue can also avoid checking every layer on each pan. The motion must be monotone while these deadlines remain in use.

## What the implementation shares

The original grouped sweep shares a state across slots with the same rule and progress origin. The competing slot projection uses an ordered gather to expand notices and gives each replacement its own track. This implementation uses both techniques. It keeps an index of rules started at the current progress, so replacements made without advancing can join an existing track. A positive advance drops this index. Every future reset has a later origin than every old track.

A track keeps a dictionary of positions and IDs. A reset removes one position, and an empty track index can be reused. Joining out of order marks the membership for sorting before the next single-track dispatch. The slot projection is built only on demand and invalidated when a position changes owner. For partial changes, nonempty notices can act as their own selection mask. A visible frame zero needs an explicit mask because zero is a real notice.

If more than half the slots need distinct tracks, the method switches once to independent slots. Each slot inherits the current immutable state and deadline of its track. This heuristic can lose sharing if later resets restore common origins. Edits always follow the row's notices. Position determines order even for duplicate IDs.

## Why one step is enough

At the start of a row, each deadline is the first progress value at which a boundary could be crossed. When the sample reaches that deadline, compute the boundary following it. A sample strictly before this second boundary crossed exactly one. Equality requires the general calculation.

* A frame advances to its cyclic successor. The successor's hold gives the distance to the following boundary. A longer jump uses the cumulative holds, remainder and binary search. Complete cycles can return to the old frame, in which case only the deadline changes. A clip with one frame can sleep indefinitely.
* For a new level j and scale s, consecutive triangular thresholds differ by s times (j + 1). Longer jumps use the integer square root and emit every earned level in order.
* With usage u and pack size p, an integral p / u shifts the first shortage by exactly that many progress units after one purchase. Otherwise, or on a longer jump, divide absolute starting coverage minus total demand by p using floor division with remainder. The negative quotient is the cumulative purchase count at a shortage. The remainder is available inventory. The next shortage occurs after one more unit than that inventory covers.

These recurrences are specific to the rules. The reusable requirement is a cheap exact successor deadline and a way to recover the sampled state on a large jump. Integer arithmetic avoids rounding at boundaries.

## Scheduling and costs

Let G count allocated track indices including vacant ones, N count slots and D be the bit length of G. Initially the algorithm scans G deadlines only on a wake. After two sparse scans it builds a binary min-heap in O(G) work. A scan is sparse when twice the number of due tracks times D is less than G. A queued wake with q distinct due tracks costs O(q log G) for queue operations plus stale entries. Each reset can leave a stale entry. Comparing with the current deadline rejects old times and collecting by index removes duplicate times. Rebuilding above twice the allocated width bounds queue storage. A stale minimum can cause an extra wake.

If q times D reaches G, the algorithm discards the heap and scans the current row before emitting anything. An immediate burst doubles the number of sparse scans needed to try again, capped at twice D. A successful queued wake resets that threshold. No future rows are inspected.

For simultaneous grouped changes in queue mode, sorting E recipient positions costs O(E log E). The method uses a linear projection instead when the estimated sorting work reaches N. A dense scan can likewise require O(N) dispatch. A single group emits in membership order, with a possible one-time sort after joins. Setup includes rule hashing, cumulative frame endpoints, indexing and slot assignment. Storage includes O(N) index entries, live compiled rules and the complete output. All rows, final slots, events and requested reward entries still have to be handled. These bounds count ordinary integer operations and assume typical dictionary costs.

## Checks and limits

Run `check.py` with the original module and competing module as its two arguments. It compares the full nested types, values and order against direct evaluation for the strong sweep, grouped sweep, slot projection and this implementation. Both visible seeds, 90 generated traces and 16 constructed cases gave 114 jobs and 27,980 events. All replies matched, including 32 saved replies checked again after subsequent calls.

The checker separately models track crossings by subtracting cumulative boundary counts. The table combines seeds 1 and 2. Both layouts had the same number of due tracks in these jobs. The competing slot projection performs the general calculation on each due track. The last column counts those calculations remaining after the one-step test.

| Application | Due track visits | General calculations remaining |
| --- | ---: | ---: |
| Display frames | 316 | 0 |
| Player levels | 246 | 47 |
| Parts | 349 | 95 |
| Frequent player replacements | 1,331 | 107 |

The general calculations are frame search, level inversion and pack division respectively. Each avoided calculation still costs a boundary test and successor arithmetic. The counts do not measure execution time.

In a separate staggered case for each rule, 128 distinct tracks cross once each over 128 rows. Both existing sweeps and the projection inspect 16,384 deadlines in their wake loops. Here the first two scans inspect 256 deadlines, then a heap built from 128 entries handles 126 removals and 126 insertions. For this family the scheduling work grows from quadratic to O(N log N). Final output still includes all 128 events and 128 slots.

An adverse trace repeatedly gives 128 parts bins two isolated purchases followed by a purchase in every bin. The first burst discards the newly built heap after 16 distinct due entries. Backoff prevents further builds in that pattern. The algorithm still pays for all 36 scans plus the failed queue attempt. Dense jumps, frequent reassignments, long rule tuples and large outputs can all favor the simpler projection or sweep.
