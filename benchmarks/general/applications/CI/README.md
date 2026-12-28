# Factory dispatch board

A planner wants to see the 40 work orders with the greatest forecast lateness. The score is the projected finish time minus the promised finish time, in minutes. Positive scores indicate an expected delay. Negative scores indicate spare time. Smaller order IDs break ties.

The synthetic plant has 3,072 open orders distributed among 48 work cells. Each order starts with its cell delay minus a scheduling allowance. Estimates move in five-minute increments. In 40 polls, most batches report one to three cells, while periodic shift reviews report six to ten. A cell revises its queue by five or ten minutes in either direction, with occasional extra adjustments to individual orders. Four polls have no new reports.

## Interface

`cases(seed)` supplies an initial score tuple, the display size k and a tuple of batches. Order IDs are fixed positions in the initial tuple. Each batch contains distinct IDs paired with absolute replacement scores. `special(initial, k)` builds an independent board. Each `apply(batch)` returns the complete ordered tuple of k IDs after all replacements, including on an empty poll. No future batches are needed.

```python
from workload import special

board = special((12, 9, 9, 1) + (0,) * 252, 2)
assert board.apply(()) == (0, 1)
assert board.apply(((0, 7), (3, 9))) == (1, 2)
assert board.apply(((3, 11),)) == (3, 1)
```

## Manual implementation

For n orders, the integer key `id - n * score` sorts higher scores first and smaller IDs first on ties. Its remainder modulo n recovers the ID. The board stores every current key and keeps a sorted list of candidates that includes a reserve below the visible positions.

The target list size b is k plus the larger of k and 16, capped at n. Setup builds a heap and removes the b smallest keys when b is below a quarter of n. Otherwise it sorts all keys. The candidate cutoff initially admits those b keys, or every legal key when b equals n.

On each edit the board removes the old key if it qualified and inserts the new key if it qualifies. Edits entirely outside the cutoff only change the stored key. If the list exceeds twice its target, the board retains the best b and tightens the cutoff. Every excluded key is therefore worse than every retained key.

If fewer than k remain after a batch, the board refills from the complete current data. It also rebuilds directly for batches covering at least a third of all orders. For smaller batches, if every changed key ranks below the previous kth order both before and after its edit, the prior immutable answer remains valid.

Storage is O(n). A rebuild costs O(n + b log n) with the heap or O(n log n) with sorting. Binary search locates a candidate in O(log b), but list shifts can cost O(b) per edit. A new reply takes O(k) to materialize. Frequent demotions of leaders can exhaust the reserve, and large boards can make shifts costly. The method ranks the supplied estimates. It does not schedule machines or predict completion times.

Run `python3 -B check.py` with Python 3.10 or later. Each answer is checked against a stable full sort. Additional cases cover ties, score limits, reserve depletion, large batches, saved answers and interleaved boards.
