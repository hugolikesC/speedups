# Dispatch queue

`cases(seed)["dispatch-queue"]` returns `((initial, k), requests)`. Each index
is a reusable task slot. A score of `-10**12` marks a vacancy. Active tasks
have priorities 1 through 32. The dispatcher asks for 1,024 IDs from 8,192
slots, initially holding 6,144 tasks.

Each of the 80–92 requests is a tuple of distinct `(ID, new_score)` writes.
Every seventeenth poll, starting at zero, is empty. Other polls complete
128–319 tasks from the preceding dispatch list, or 512–639 on every eleventh
poll that does not coincide with an empty one. They also cancel 0–47 waiting
tasks and raise 48–191 others by 1–6 levels, capped at 32. New jobs occupy
previously vacant slots, bringing occupancy within 48 of 6,144. All selections
use the pre-batch state. At most 1,659 writes per poll give a bound of
152,628 writes. The local seeded generator samples ordered lists by partial
Fisher–Yates shuffles using only `Random.random()`.

## Exact ranking

`special((initial, k)).apply(batch)` commits all writes, then returns a tuple
of exactly `k` IDs by decreasing score and increasing ID. Vacancies still rank
when fewer than `k` tasks are active.

```python
from workload import special

q = special(((2, 4, 4, 1), 3))
assert q.apply(()) == (1, 2, 0)
assert q.apply(((1, -10**12), (3, 4))) == (2, 3, 0)
assert q.apply(((0, -10**12), (2, -10**12))) == (3, 0, 1)
```

Each of 34 bands holds an ID set and a lazily sorted list. The middle
32 bands each contain one priority and sort by ID. The outer two accept
all other legal scores and sort by `(-score, ID)`. Every ID belongs to
exactly one band. A change invalidates the source and destination lists,
even if both bands coincide. Concatenating lists from highest to lowest
therefore gives the full ranking, so traversal stops after the first `k`
IDs. Empty and unchanged batches reuse the last immutable answer.

The index uses O(N) space and takes O(N) expected time to build. With
amortized constant-time set updates, a changed batch of m writes costs
O(m + 34 + k) plus the work to rebuild invalidated lists reached by the
query. Each rebuild scans the set's allocated slots and sorts d members
in O(d log(d + 1)) time. Charge list disposal to its creation. A large
frequently changed band can entail O(N log N) sorting per poll. An unchanged
batch costs O(m + 1). Generating R requests uses O(R N log N) time and
O(N) scratch space in addition to the returned data.

## Replay

Run `python3 -B check.py` from this directory with Python 3.10 or newer.
The check compares both generated streams (seeds 1 and 2), edge cases and
stress batches against a full sort and checks retained answers.
