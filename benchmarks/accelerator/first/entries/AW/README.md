# Stable top positions from repeated readings

A single request can have many positions and just a few different readings. For example, suppose 12 positions hold the readings

    9 2 9 4 2 9 3 2 6 9 2 3

With an identity score and post step, the first three winners are positions 0, 2 and 5. Evaluating five distinct readings identifies 9 as the unique best reading. Counting its occurrences confirms it can fill all three places. Searching for each match from just after the previous one visits each position at most once in that search. This case needs neither a score vector of length 12 nor a sort.

## Selection rules

A single frame starts with a dictionary in first occurrence order. Every copy of a reading has the same result because both callbacks are pure and the fields stay fixed within a frame. A frame with one distinct input therefore has a known ranking without any callback. For all distinct inputs the program evaluates the two stages in order over the original tuple. Otherwise it evaluates them once per distinct reading.

For one winner, the first distinct key attaining the maximum also has the earliest winning position. For a larger request, selecting occurrences of only one winning key is safe when no other key shares the maximum and enough copies exist. If all distinct keys tie, the first k positions win. When just some keys tie, the program expands the results in position order. For example, with absolute value as the final step, readings 2, -2, 2 must put position 1 ahead of position 2.

For requests of at most a quarter of the positions, the program checks whether the maximum alone fills the request. This cutoff limits repeated index calls. It is a cost heuristic. For a full score vector the same test counts the maximum across all tied keys. If the test fails or is skipped, a stable descending sort of ascending position indices preserves tie order. Requests for all values skip ranking entirely.

## Multiple frames

A dictionary computes the final value on a missing key. It lasts only for this job. A repeated tuple with equal field state reuses its complete previous reply. A permutation can reuse individual values while selection follows the new order. Every actual field change clears both forms of reuse before answering, even on an empty frame. This covers changes to conditional reads without keeping readers or dependency lists.

## Costs and limits

With ordinary dictionary hashing, discovery, lookup and maximum selection take linear work in the number of positions, apart from callback and integer costs. Sorting can take O(n log n) for n positions. The single frame table uses one entry per distinct reading. Multiple frames can retain every distinct reading since the last effective edit. Clearing that table costs work proportional to its size. Expanded values and sorting can need linear temporary space in addition to the requested replies.

Cheap callbacks on distinct inputs can make the initial dictionary wasted work. A rare maximum can add a count before a full sort. Unrelated field edits discard useful answers, and a stream of disjoint requests can fill a dictionary with no later hits. Large integers and colliding hashes can increase costs further.

The checks compare exact tuple contents and types against independent per-position evaluation and a full sort, including tied scores from different readings and field changes that initially leave results equal.
