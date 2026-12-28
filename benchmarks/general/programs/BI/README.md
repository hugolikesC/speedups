# Reusing ordered products around a moving split

This experiment asks when overlapping range queries can reuse an index
even if neither endpoint repeats. All three implementations accept one
`(job, items, events)` tuple and return a tuple of replies in query order.
A `(0, l, r)` event queries the current half-open interval [l, r). An
empty query returns `None`. A `(1, i, value)` event replaces one item and
produces no reply. Use valid indices, immutable tuples and small integers.

## Three applications

* Job 0 tracks shipments into a bin with capacity 100. Each signed change
  clips the level to [0, 100]. The reply contains the net change before
  clipping and the final levels from initially empty and full. For any
  initial level x, add the net change and clip between the two final levels.
* Job 1 measures excursions in signed sensor readings. The reply gives
  the total, greatest prefix sum, greatest suffix sum and greatest contiguous
  sum, allowing an empty subrange. An excursion crossing a boundary combines
  the left suffix with the right prefix.
* Job 2 plans passage through two parallel production lines. A station
  holds four costs in row-major order for entering and leaving on either
  line. The reply gives the minimum total cost for each entry and exit
  pair, minimizing over intermediate choices.

```python
from trial import direct, strong, optimized

job = (0, (90, 30, -80), ((0, 0, 3), (1, 1, -30), (0, 0, 3)))
assert direct(job) == strong(job) == optimized(job) == ((40, 20, 20), (-20, 0, 0))
```

## How the index works

The direct method scans raw ranges, using a running minimum for the sensor
case. The strong control builds a flat segment tree and repairs the path
of a correction until its product stops changing. It uses separate left
and right accumulators to preserve order.

The optimized method keeps one split p. It scans ranges of up to four
items directly. For a longer query it reuses p if l < p < r. Otherwise
it drops the index and places a new split inside the middle half of the
query. Remove a quarter of the items at each end, rounded down. The
highest differing bit of the remaining first and last positions identifies
the coarsest binary boundary between them. This favors a shared boundary
for nearby selections and avoids placing it too close to either edge.

For intervals crossing p, retain suffix products ending just before p
and prefix products starting at p, shortest first. Extend left by prepending
and right by appending. Joining the selected suffix to the selected prefix
uses each item exactly once, including duplicates. A correction at i < p
keeps only the first p−i−1 entries on the left. A correction at i ≥ p
keeps the first i−p entries on the right. The opposite side stays valid.

A cold range of n items takes n−1 joins including the final join, just
like folding its items directly. Saving the intermediate products costs n
list entries. A covered query needs a single join. Reuse pays when enough
joins are avoided to cover storage, indexing and invalidation. The cutoff
of four is a heuristic. No query examines future requests.

## Scope and replay

For N items, all methods take O(N) setup space and time, plus storage
for returned replies. With fixed-size products, scans cost O(n) per
query. Tree queries and updates cost O(log N). A covered split query
costs O(1) plus one step per newly reached item. A miss can scan the
range. Truncating or replacing the index costs time proportional to
released entries, up to O(N). Direct scans copy a range slice, and the
optimized method also slices for its short scans.
No state is shared across jobs.

The method requires an exact associative product. It needs neither
commutativity nor an inverse. Different grouping can change floating-point
answers. Alternating disjoint windows, corrections near the split, and
very short queries can favor a tree or direct scan. The adverse workload
pairs scattered short stock queries with frequent corrections.

Run `python3 -B check.py` in this directory with Python 3.10 or newer.
The checks compare complete ordered answers for seeds 1 and 2, use
independent small enumerations and exercise repeated corrections, empty
queries, unequal lengths and the stability of saved replies.
