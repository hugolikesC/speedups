# League table

`cases(seed)["league-table"]` returns `((initial, 10), requests)` for a synthetic
online league with 4,096–6,144 players. Each initial score sums 12 independent
results worth 3 points for a win, 1 for a draw and 0 for a loss. This models
a standings snapshot without reconstructing earlier fixtures.

The 80–96 polls start with an empty batch. Later polls report zero to four
matches each. New pairings come from either the initial top 32 or a sample
of 96 other players. Rematches keep updates concentrated. Both players
report their new total, including the unchanged score of a losing player.
The generated matches only add points.

## Ranking

`special((initial, k))` copies the scores. Each index is a stable player ID.
A call to `apply` commits a tuple of `(ID, new_score)` pairs with distinct IDs
and returns the first `k` IDs by descending score, then ascending ID.

```python
from workload import special

table = special(((7, 9, 9, 8), 2))
assert table.apply(()) == (1, 2)
assert table.apply(((0, 9), (3, 10))) == (3, 0)
assert table.apply(((3, 6),)) == (0, 1)
```

The engine stores the leading `k` keys `(-score, ID)`. It fixes the old
kth key for the entire batch, removes changed players' qualifying old
keys and adds qualifying new keys. Every unchanged player outside the
old leaders still ranks below that cutoff. Thus whenever at least `k`
keys remain, sorting and trimming them gives the exact answer. A score
correction can leave fewer than `k` keys, requiring a fresh scan.

A scan visits IDs in order and trims the candidate list to `k` each time
it reaches `2k`. Once trimmed, a later ID tied on points with the cutoff
cannot displace it. Construction and rescans take O(N log(k + 1)) time.
Storage is O(N), including temporary candidates.

For fixed k = 10, a batch of m updates that leaves all leading keys
untouched takes O(m + 1) time and reuses the saved tuple. Otherwise,
at most ten removals and a sort of up to m + 10 keys cost
O((m + 1) log(m + 2)), plus O(N) if a rescan is needed. Repeated
demotions can force repeated scans.

## Replay

Run `python3 -B check.py` from this directory with CPython 3.10 or newer.
The checks compare replies against a stable full sort for seeds 1 and 2,
mixed corrections, ties, full replacements and boundary scores. They
also verify independent engines and retained answers.
