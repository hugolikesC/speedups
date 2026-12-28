# Delivery dispatch by predicted lateness

A dispatcher reviews the k stops with the least time to spare on a fixed
manifest. A score is the estimated arrival minute minus the promised
arrival minute. Positive values mean late, zero means on time and negative
values mean early. Larger scores come first. Equal scores use smaller
zero-based manifest IDs first.

`cases(seed)` supplies the initial scores, k and a sequence of batches.
Each pair in a batch replaces one stop's score. IDs are unique within
a batch. Apply every replacement before returning the ordered tuple of
k IDs. An empty batch requests the current board.

```python
from workload import special

board = special((5, 0, -3, 5, 7, -2, 1) + (-20,) * 249, 2)
assert board.apply(()) == (4, 0)
assert board.apply(((4, -1), (2, 5))) == (0, 2)
```

## Traffic

Each synthetic session has 44 to 52 routes, each with 62 to 77 stops.
Initial estimates combine a route delay, a trend along the route and
the time allowed before each promise. The board displays 18, 24 or 30
stops. The 48 batches mix individual corrections, departure updates,
a disruption affecting neighboring routes, recovery, two fleet forecasts
and three unchanged refreshes. Route updates combine a shared shift
with local variation. Only replacement scores reach the board.

## Manual implementation

The board copies the scores and builds its first ranking on demand.
For a small display, it counts stops by minute and chooses the minute at
rank 3k as a lower bound. It keeps every ID at or above that bound,
including all ties. Every later change updates the scores and maintains
membership. If all changes stay strictly below the previous kth score,
the saved tuple remains valid. A change reaching that score may win a tie.

When fewer than k candidates remain, the board rebuilds the pool from all
scores. Otherwise every excluded stop ranks below every candidate. The
board sorts candidate IDs ascending, then stably by descending score.
Above 6k candidates it tries to raise the bound to the new minute at rank
3k. For displays covering at least a third of the manifest, it simply
sorts the full manifest on nonempty batches.

For n stops, d distinct scores and p candidates, a rebuild takes expected
O(n + d log d) work before ranking. A batch of b changes takes expected
O(b + 1) work if it leaves the answer untouched below the cutoff.
Reranking costs O(p log p) without a rebuild. Storage is O(n).
Large ties can keep the entire manifest in the pool. Repeated drops in
the leading scores can force repeated rebuilds.

Run `python3 -B check.py` to compare every batch with a stable full sort
and check interleaved boards and saved replies.
