# Exact top k with indexed heaps

`engine.make((scores, k))` takes a tuple of N integer scores and a fixed
`1 <= k <= N <= 2**31`. Scores are in `[-10**12, 10**12]`. An ID is a
zero-based index. Pass `apply` a tuple of distinct-ID `(id, new_score)`
pairs. It commits the entire batch and returns an immutable tuple of k IDs
in descending score order, with smaller IDs first on ties.

```python
from engine import make

board = make(((7, 4, 7, -2), 2))
assert board.apply(()) == (0, 2)
assert board.apply(((0, 4), (3, 7))) == (2, 3)
assert board.apply(((3, 4),)) == (2, 0)
```

The rank `score * 2**31 - id` makes every comparison strict. A score
difference of one exceeds the largest possible ID difference. A min-heap
holds the k winners and a max-heap holds everyone else. The inverse map
stores `~j` for winner slot j and `j` for the other heap. A score change
therefore needs just one sift along a path in its current heap.

After all edits, exchange the two roots while the strongest outsider
outranks the weakest winner. At each exchange at most k−1 IDs outrank the
incoming ID, and at least k outrank the outgoing ID. Both moves are final.
When the roots stop crossing, all k winners outrank every outsider.
Sort the previous ordered winners plus the incoming IDs and keep the first
k. This preserves existing sorted runs for Python's sort. Empty batches,
unchanged scores and outsider-only edits without promotions reuse the last
tuple.

Construction sorts all N IDs in O(N log(N+1)) time. For m edits, c actual
score changes and x exchanges, heap maintenance takes
O(1 + m + (c + x) log(N+1)) time. Each exchange involves at least one
changed ID, so x is at most min(c, k, N−k). Refreshing the answer can cost
O(k log(k+1)) even for a small batch, and a winner score change triggers
a refresh even if the order stays the same. Storage is O(N) per engine,
including temporary lists. Each ID has one heap entry.

Run `python3 -B check.py` in this directory with Python 3.10 or newer.
The checks compare against a full sort, verify both heaps and the inverse
map, and retain replies across interleaved calls and engine destruction.
