# Sharing range reductions across overlapping groups

Suppose a monitoring panel asks for both a short measurement and the trend through the end of a trace at every starting point. A sweep around a common sample can answer many requests together. The short windows can also force that sweep to start over repeatedly, rereading the long tail each time.

This implementation uses two sorted endpoint lists to decide when independent sweeps are safe. When they would overlap, a segment tree over the gaps between requested endpoints shares work across all the windows. The tree scans a gap only on first use. It skips holes in the requested coverage, even when the holes are much longer than the ranges.

## Interface

Call `improved((operation, data, windows))` on one immutable batch. Windows are a tuple of half-open integer pairs within the data. Replies form a tuple in the original order, including duplicates. Each invocation constructs and releases its own tables.

| Operation | Data | Reply for one window | Empty reply |
| --- | --- | --- | --- |
| queue | Release and duration pairs of nonnegative integers in processing order | Total duration and earliest finish starting at zero | (0, 0) |
| pressure | Integer samples | Minimum, maximum and largest decline from an earlier peak | None |
| lines | ASCII string with LF as the sole separator | Break count, first and last line lengths and maximum length | (0, 0, 0, 0) |

## When two sweeps suffice

Sort the starts and stops independently, retaining their multiplicities. Among the remaining windows, let H be the first stop. Find the number r of starts strictly before H by binary search. Every one of these r windows contains the point at the last such start. If their r-th sorted stop precedes the next start, the first r stops must belong to those same windows. No later start could have supplied any of them. Thus the group closes before the rest of the data. Remove both runs and repeat.

A stop equal to the next start works as well once empty ranges have been excluded. For example, [0, 7) together with [3, 3) has the same endpoint lists as [0, 3) together with [3, 7). On an ambiguous boundary the code checks for empty ranges, removes them if present and restores their replies by position. A genuine crossing sends the batch to the tree before any numeric sweep starts.

Within each closed group, grow summaries in both directions and save one per distinct endpoint. The original windows themselves recover the correct pairings. For example, [2, 7), [0, 5) and [1, 6) on readings (16, 12, 8, 3, 10, 6, 1) share sample 2. The first answer is (1, 10, 9). The peak of 16 outside that window has no effect.

The implementation draws on the shared core and outward scans of the original range reducer and the specialized pivot sweeps of the independent competitor. The two numerical kernels retain its reverse queue update and pressure thresholds.

* A queue fragment with duration d and finish f maps time t to max(t + d, f). Prepending a job adds a candidate finish equal to its release plus the new total duration.
* The greatest decline across a join is the left high minus the right low. Compare it with both internal declines. Repeating the pivot in both summaries adds no new decline. A forward sample can increase the decline only below high minus decline. The reverse threshold is low plus decline.
* For text, an LF shared by all windows separates the two arms. Count it once. Each arm tracks its outer line, break count and maximum. An extension can create a wider line only within itself or where it meets the previous outer line. No line crosses the chosen LF. This avoids an index of every line in the source. Without a shared LF the code uses the tree, or just lengths when one common group spans no breaks.

Leading text excerpts up to 128 characters use direct searches and splitting. This fixed work allowance avoids sorting an entire batch of small excerpts. The first longer window sends the remaining batch to the general planner. Ordering can affect setup and repeated text inspection.

## Crossing windows

Coordinate compression and lazy segment trees are established techniques. Here each leaf is the range between consecutive distinct endpoints. Every requested interval is a concatenation of whole leaves. The usual binary range decomposition selects disjoint nodes entirely inside that interval. A node computes its two children on demand, joining the left before the right, and keeps the result. During a query the left accumulator appends pieces and the right accumulator prepends them. This preserves order even for noncommutative operations.

Every visited leaf belongs to at least one requested interval, and the decomposition covers every requested position. Memoization therefore passes each covered position to a leaf reducer once. For text the tree keeps both outer line lengths because a join can occur anywhere. A peak decline, line maximum or late release can survive arbitrarily many joins.

The same tree could summarize controls on a machine with a small fixed set of states. Store the final state for each possible starting state. Compose the two transition tables in execution order. Resets that discard the prior state are valid, since the method never inverts a transition.

## Work and limits

For q windows covering U distinct positions, the expected bound is O(U + q log(q + 1)) with ordinary dictionary costs, constant-size summaries and unit-cost arithmetic. Sorting, the empty-range retry, tree construction, lookups and ordered output are included. Tree queries visit O(log(q + 1)) pieces each after charging each new node once. Tables use O(q) space, plus temporary slices and split strings as large as a scanned gap. Large Python integers add arithmetic costs. Numeric reducers process U positions. Text also pays for delimiter searches and bounded short excerpts, which can inspect the same characters again.

For each i from 0 through 63 request [i, i + 1) and [i, 256). The numeric grouping rules both form 64 groups. The sum of their spans is 14,368 positions for ascending outward scans and 14,176 for descending pivot sweeps. The tree with a counting reducer visits 256 positions and performs 256 joins. These are modeled spans and checked operation counts for 128 requests. They exclude sorting, allocation, dictionary work and the cost of each join. With a linear number of such starts in the first half of a growing trace, both span sums grow quadratically.

This eliminates a particular source of repeated work. On a single common group both earlier sweeps already cover the source once. Sorting both endpoint lists and storing both arms can lose there. One crossing can force a tree for an otherwise simple batch. Repeated short excerpts can favor exact deduplication, and the competitor's line index can be attractive when many long queries cover nearly all the text. The counts establish no elapsed-time advantage.

## Checks

Run `python3 -B check.py TRIAL_FILE COMPETITOR_FILE` with Python 3.10 or later and the two reviewed modules. The checks compare direct, strong, optimized, competitor and improved on both visible seeds and additional cases. They compare full values and types and revisit saved replies. They include all three-window multisets on a three-position input for each operation, long unbroken lines, large integers, empty and touching ranges, duplicates and the suffix family above. A separate ordered concatenation test checks that the tree skips an uncovered gap.
