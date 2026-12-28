# Exact top k with a reserve

`engine.make((initial, k))` builds an independent ranking. The tuple
`initial` holds N integer scores indexed by ID. Each call to
`apply(request)` commits a tuple of distinct-ID `(id, new_score)` updates
and returns a persistent tuple of the first k IDs by descending score,
then ascending ID. An empty batch reads the current result.

Inputs use plain tuples and integers with `1 <= k <= N <= 2**31`,
`0 <= id < N` and scores in `[-10**12, 10**12]`.

```python
from engine import make

board = make(((9, 7, 7, 1), 2))
saved = board.apply(())
assert board.apply(((0, 6), (3, 7))) == (1, 2)
assert board.apply(((0, 7),)) == (0, 1)
assert saved == (0, 1)
```

## Two cutoffs

A full ranking stably sorts ascending IDs by descending score. The pool
starts with the best `k + r` IDs, capped at N, where `r = max(32, k // 4)`.
Its floor is the last retained key. Larger keys `(score << 31) - id`
rank higher. A one-point score difference outweighs any ID difference,
so this order also resolves ties exactly.

During a batch the floor stays fixed. Each update maintains the pool as
**all** IDs at or above that floor. With at least k members, the pool
therefore contains every winner. The second cutoff is the pre-batch kth
key. A changed ID counts as a hit if its old or new key reaches that
cutoff. The engine decides once, after the entire batch.

1. With no hits and at most `k + 2*r` candidates, reuse the answer.
2. Rebuild from all scores if fewer than k candidates remain, or if the
   batch and the pool each cover at least half the IDs.
3. For one hit whose new key reaches the old cutoff, remove the changed
   winner or the displaced last winner and insert the changed ID in
   order. The remaining winners retain their relative order. This path
   requires a pool within the size limit.
4. Otherwise sort the pool. Above `k + 2*r` members, keep its best
   `k + r` and raise the floor. Every excluded ID stays below it.

## Costs and limits

For batch size b and post-update pool size c, processing the updates
costs O(b) with expected amortized dictionary operations. A single
insertion adds O(k) for search and tuple construction. Pool sorting adds
O(c log(c + 1) + k) in the usual dictionary cost model. Initialization
and full ranking cost O(N log(N + 1)). Engine storage including temporary
work is O(N). Repeated drops through the floor can force frequent full
rankings. The reserve size and half-coverage rule are heuristics.

## Replay

Run `python3 -B check.py` from the directory containing both Python files
on CPython 3.10 or later. The check compares against an independent sort
across small exhaustive transitions, cutoff ties, reserve churn, and
random batches with seeds 1 and 2. It also interleaves engines and checks
saved answers after releasing them.
