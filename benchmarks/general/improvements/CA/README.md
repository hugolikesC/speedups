# Sharing overlapping views by a common grid point

A job asks for ordered slices of one transformed source. The same output position always has the same value, even when computing it reads a neighboring input. This permits two kinds of reuse. Identical windows can share an immutable answer. Different windows can share the work of transforming their common positions.

For example, a sensor viewer could request many sections of a calibrated signal. A fixed smoothing rule that uses neighbors in the full recording can share values across sections. A rule that pads at the edges of each displayed window breaks the assumption.

## Planning a job

An insertion-ordered dictionary keeps each distinct pair of endpoints once. A spread sample of up to sixteen distinct windows suggests whether the requests are disjoint. If so, a sweep of all sorted distinct windows must confirm separation before independent rendering. This full check prevents a misleading sample from hiding later overlap.

For the overlapping path, choose a power of two W by rounding the median sampled width down, with a minimum of one. For a window from a to b, take the last integer in the grid cell containing a. This is a bitwise OR of a with W minus one. Use that point if it is at most b, otherwise use a. Store the smallest start and largest end for each chosen point. Each window keeps a reference to its group's bounds.

For example, with W equal to eight, windows from 1 to 10 and from 6 to 12 both choose 7. Their group covers 1 to 12. A window from 10 to 21 chooses 15. A final sweep merges these groups into the single range from 1 to 21.

## Why the reduction is exact

Every member of a group starts at or before its point and ends at or after it. The member with the earliest start covers the left side up to the point. The member with the latest end covers the right side beginning there. This works for half-open intervals because adjacent windows leave no gap. Empty windows contribute no positions.

Group bounds therefore describe the exact union within each group. Sorting those bounds by start lets the sweep absorb every overlapping range, including bridges that arrived late. Once the next start reaches the current end, no future start can overlap the current block. Each requested position is transformed exactly once, regardless of the chosen grid width. After rendering, the shared group references contain the block and its origin. Subtracting that origin recovers each requested slice. The dictionary restores repetitions in input order. All state belongs to one call.

## Comparison and costs

The sorted batch method shares contiguous transformed results within a batch. The open span method avoids sorting but can evict a useful span or leave two spans connected by a later request. Both can choose independent rendering from an early sample. Here the grouping rule uses a common point, followed by a global interval union sweep. The rolling displacement loop, inline grayscale conversion and joined HTML escaping follow the open span implementation. The HTML separator U+0080 is absent from both ASCII lines and the escape replacements.

Let Q count requests, D distinct endpoint pairs, B groups, U distinct requested positions and S the sum of lengths over distinct pairs. With ordinary dictionary costs, planning takes O(Q + B log(B + 1)) work on the grouped path, plus O(D log(D + 1)) when a tentative disjoint sample calls for full sorting. Rendering covers U positions and final slices copy at most S entries or bytes. Result assembly uses Q references. Beyond the returned views, temporary storage includes O(D) metadata and up to U transformed positions. Text length and integer size also affect cost.

One test rotates through 32 separated regions with four offsets per region. The 672 windows of length 12 have 128 distinct endpoint pairs. Each region covers 15 positions. The two early sample rules select independent rendering for 8,064 positions per source. The grid uses 32 groups and renders 480 positions with at most 1,536 slice entries. Direct-index memoization also transforms 480 positions and checks all 8,064 positions against its table.

Across the six overlapping examples from the two seeds, 464 requests reduce to 427 distinct pairs and 20 groups in total. They cover 1,125 positions across jobs. Other sharing methods can already reach the same transformation count. The two disjoint examples cover 4,081 positions with no repeated work to remove. Hashing and sorting short disjoint windows can lose to a simple loop. A poor width can give almost every window a separate group. Keeping all blocks until slicing also costs more memory than releasing each batch. These counts give no timing result.

Run `check.py` with the original module followed by the competing module as its two arguments. It compares all five implementations with an independent scalar oracle, including nested types, saved answers, exhaustive small triples, late bridges and repeated regions.
