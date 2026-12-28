# Quiz standings

`cases(seed)["quiz-standings"]` returns `((initial, k), requests)`. The tuple
`initial` holds absolute scores indexed by zero-based player ID. Each request
is a tuple of distinct IDs paired with their replacement scores. Construct
one board with `special((initial, k))`. Each `board.apply(request)` commits the
batch and returns the first k IDs as a tuple, highest score first and smaller
ID first on ties.

```python
from workload import special

board = special(((7, 9, 7, 8, 8), 2))
assert board.apply(()) == (1, 3)
assert board.apply(((0, 8),)) == (1, 0)
assert board.apply(((1, 6), (4, 9))) == (4, 0)
```

## Synthetic review traffic

A local seeded generator chooses 4,096–8,192 players and 10–25 visible
places. Each initial score counts the set bits in a random 24-bit value,
modeling 24 equally weighted questions. Twelve review waves each follow
four or five idle refreshes. Each wave sends one to three packets of one
to eight distinct players. The first packet samples the initial top 4 × k
players, and later packets sample everyone. Reviews add one point, confirm
the score or deduct one point with weights 3, 1 and 1, clamped to 0–24.
Two idle refreshes at each end give 64–100 requests and at most 288 writes.
The fixed priority group models a review queue chosen before scoring resumes.

## Maintaining the standings

A smaller `(-score, id)` pair ranks higher. An initial stable sort selects
up to k + 16 players. The pool contains exactly those pairs at or above the
rank of the last selected player. This boundary stays fixed across changes
until the pool is trimmed or rebuilt. A separate cutoff is the kth pair.
Every score change is recorded, including those below both thresholds.

If no changed pair reaches the old cutoff either before or after its change,
the same winners remain in the same order. Otherwise the engine sorts the
pool once after the batch. Every omitted player ranks below every pooled
player, so the first k pairs suffice. If fewer than k remain, a full sort
replenishes the pool. Sorting also trims an oversized pool back to k + 16,
even on an unchanged display if the pool grows past twice that size. The
reserve size is a heuristic for short packets. The engine accepts arbitrary
valid replacement scores, including negative scores.

Construction and replenishment cost O(N log N). Empty refreshes return the
cached tuple in O(1). With ordinary set costs, a batch of b writes costs
O(b) plus O(p log p) if the pool of p pairs needs sorting, or a full
replenishment if depleted. Large changes or repeated demotions can force
full sorts. Storage including temporary sorting space is O(N).

Run `python3 -B check.py` in this directory with CPython 3.10 or later.
