# Store stockouts

Run `python3 -B check.py` in this directory with Python 3.10 or later.
The check compares each answer with a full sort, including both generated
streams, signed extremes, full replacements, interleaved queues and saved replies.

`cases(seed)["store-stockouts"]` returns `((initial, 64), requests)`.
Each of 48–64 stores carries 128 products. ID `128 * store + product` uses
zero-based indices. A product number divisible by 16 marks a featured line.
Scores are replenishment priorities.

| Units on hand | Score |
| --- | --- |
| 0, featured | 4 |
| 0, other | 3 |
| 1 | 2 |
| 2–3 | 1 |
| 4 or more | 0 |

Initial counts are drawn from 0–12. An empty poll precedes 75–95 events.
Each event has 12 equally weighted choices. One polls, five process a basket
of 1–12 units at one store, two refill 1–4 adjacent 16-product aisles, two
recount one product across all stores and two recount 1–6 consecutive stores.
Purchases stop at zero and repeated products share one update. Refills raise
counts of at most three to 6–12. Recounts draw fresh counts from 0–12.
Scans report every visited ID, including unchanged priorities. On seeds 1
and 2, at least 256 items share the score at rank 64 after each batch.

## Queue

`special((initial, k)).apply(request)` commits all distinct-ID
`(id, new_score)` pairs, then returns the first k IDs ordered by descending
score and ascending ID. For example, reducing the featured item's priority
lets the next tied ID enter the queue.

```python
from workload import special

queue = special(((4, 3, 3, 3, 0), 3))
assert queue.apply(()) == (0, 1, 2)
assert queue.apply(((0, 1), (4, 3))) == (1, 2, 3)
```

The queue keeps a score list, the set of IDs above 3 and the count at 3.
It sorts the set by ID, then stably by descending score. If needed, successive
list searches resume just after the last match to fill remaining slots from
the tie in ascending ID order. If fewer than k items score at least 3, a
stable full sort handles the lower tiers. This also supports arbitrary signed
scores within the input bounds.

The queue always updates its index. It reuses its previous tuple if every
changed ID ranks strictly behind the old last winner both before and after
its change. All old winners then remain unchanged and no outsider can enter.

For N items, b updates and H IDs above 3, storage is O(N). Construction
takes O(N) plus one ranking. Updates cost O(b) with average constant-time
set operations. A new ranking at or above 3 costs O(S + H log(H+1) + k + L),
where S is the set capacity and L the prefix searched for ties. Both can
reach O(N), since the set can retain space after deletions. Sparse
ties may require scanning the whole list. A lower cutoff costs O(N log N).
