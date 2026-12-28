# Resource requests

A scheduler has `k` slots for `N` requests. Each request's score is its
credit minus its estimated cost. It can be negative. Each slot goes to a
distinct request, even when the last admitted score is below zero.

`special((scores, k))` takes an initial tuple of integer scores indexed by
stable IDs from 0 to `N - 1`. Scores range from `-10**12` to `10**12` and
`1 <= k <= N <= 2**31`. Each `apply(batch)` commits a tuple of unique-ID
`(id, replacement_score)` pairs before returning the best `k` IDs as a tuple.
Higher scores win, with smaller IDs first on ties. Empty batches read the
current allocation.

```python
from workload import special

engine = special(((7, -4, 1, 1), 2))
before = engine.apply(())
assert engine.apply(((0, -1), (3, 8))) == (3, 2)
assert before == (0, 2)
```

## Input stream

`cases(seed)["resource-requests"]` returns the spec and a list of 72–98
batches. A local seeded generator supplies all choices via `Random.random()`.
Of 6,144–8,192 requests, 384–640 get slots. For `q` pairs (24–36), one
member lies in the first ID quarter and the other in the last. There are
`k - q` higher scores above 8. All other unpaired scores are below −8.

Each cycle starts with a poll. A repricing sets every pair to `base ± margin`
with margins from 0 to 5 and a base cycling through −3, 0 and 3. At least
one pair ties at this base. Each unequal pair takes one slot, leaving exactly
half the tied IDs admitted in ascending ID order. A steady grant also changes
hands. Smaller batches then reverse the lead of one busy pair repeatedly,
with varying neighboring pairs and occasional background changes. An
unchanged renewal closes the cycle.

## Specialist

The allocator retains every current score. Two dictionaries index IDs by
tier and store their `(-score, id)` keys. Initially the middle tier holds
scores from −8 to 8 inclusive. All better keys form a cached sorted prefix.
Only the score array tracks requests below the middle tier.

After a batch, if the prefix has `p` IDs and the middle has `f`, the condition
`p <= k <= p + f` makes the first `k - p` sorted middle IDs sufficient.
Only changes to the prefix require sorting it again. Changes confined to
excluded scores reuse the answer. If the condition fails or `f > 256`, a
full sort sets the middle to the slice `[max(0, k-64):min(N, k+64)]`.
Both new bounds include the ID so even a tie across all requests can be
split exactly.

Storage is O(N). Initial partitioning takes O(N) before sorting. With
amortized constant-time dictionary operations, processing `m` updates costs
O(m) plus O(f log(f+1) + k) when refreshing the answer and O(p log(p+1))
when sorting the prefix. Repartitioning costs O(N log(N+1)) and can recur
on every batch under large shifts. The workload favors a stable prefix and
a small group near the cutoff.

## Replay

Run `python3 -B check.py` in this directory with Python 3.10 or newer.
The checks compare every reply with a stable full sort, interleave instances,
and retain replies for verification after the instances are released.
