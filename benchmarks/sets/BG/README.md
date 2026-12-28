# Event ratings

`cases(seed)["event-ratings"]` returns `((initial, k), requests)`. A score's
zero-based position in `initial` is its permanent event ID. Each request is a
tuple of distinct IDs paired with their replacement scores. After the entire
batch, `apply` returns the first `k` IDs by decreasing score, then increasing
ID. An empty batch reads the current ranking.

The synthetic catalogue has 72–96 categories with 64–128 events each.
Each category supplies a typical approval percentage and a weight in
equivalent reviews. For an event with `p` positive reviews out of `v`, its
rating is `(100*p + typical*weight) / (v + weight)` rounded to the nearest
integer, with halves rounded up. This gives ties and unchanged scores even
when new reviews arrive.

The stream has 82–98 batches and a front page of 48–128 events. Small
batches add reviews to up to 12 events drawn from the whole catalogue,
a shared category or the initial category leaders. Three recalibrations
redraw category weights and resubmit every affected event. The first and
last cover subsets of categories and the middle one covers all of them.

## Exact selection

The board stores every score and a pool containing all IDs that beat or
equal a boundary pair of score and ID. It holds that pair fixed throughout
a batch, even when the event that set it moves. If at least `k` IDs qualify,
every outsider ranks below every qualifier. A change strictly below the
old kth score at both ends leaves the cached tuple valid.

To refill a depleted pool, the board estimates a threshold near rank `3*k`
from evenly spaced scores. It scans all scores, including every tie at the
threshold. If fewer than `k` qualify, it uses all IDs. The sample affects
work only. On refill, a possible change to the answer, or growth beyond
`3*k`, the board stably sorts candidates by score from ascending ID order.
It keeps up to `2*k` leaders and resets the boundary to the last one.

For a batch of size `b`, the cached path costs O(1 + b) on average with
ordinary set operations. Ranking `m` candidates adds O(m log(m + 1)).
Construction and refills can cost O(N log N) for N events. Large ties,
a skewed sample or repeated demotions can force catalogue-wide work.
Space is O(N) including scratch storage. The board accepts arbitrary
valid integer scores independently of the review model.

## Example and replay

```python
from workload import special

board = special(((80, 90, 80, 75), 2))
assert board.apply(()) == (1, 0)
assert board.apply(((1, 70), (3, 80))) == (0, 2)
```

Run `python3 -B check.py` in this directory with Python 3.10 or later.
It compares both generated streams and adversarial batches with a full
sort, interleaves independent boards and rechecks saved replies after
the boards are discarded.
