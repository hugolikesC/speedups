# Adaptive batch reuse with exact LRU boundaries

**Batch scratch track.** Use CPython 3.10 or later. The evaluator must return
the same plain string, bytes, integer or `None` every time it sees a given
string ID. Each call to `run` starts cold. The iterator consumes one batch
at a time.

```python
from candidate import run

pages = [["a", "bb", "a"], [], ["ccc", "a"]]
assert list(run(len, iter(pages), 2)) == [[1, 2, 1], [], [3, 1]]
```

## Choosing a path

Batches of at most K + 1 requests go straight through `functools.lru_cache`.
No repeat can have K other distinct IDs between uses. For larger batches,
the method occasionally times real LRU service and reads its own miss count.
It groups lengths by powers of two and keeps a cost estimate and countdown
per group. A direct decision lasts seven further visits and a scratch trial
lasts fifteen. Each trial uses the current distinct count and observed time
per miss to estimate how much work it could save. For batches of at least
8 × K requests, calibration uses the first 4 × K requests and selects a path for
the remainder. All of this work is inside `run`.

## Why the evaluator call count cannot increase

For a scratch segment with more than K distinct IDs, make a table in
first-appearance order.

1. Send the first K distinct IDs to the LRU. Removing intervening repeats
   changes only the order of already requested keys. Each first lookup has
   the same hit or miss as ordinary service. Every later distinct ID must
   miss on first use because K other IDs already preceded it.
2. Find the last K distinct IDs by scanning backwards. Touch the IDs shared
   with the first K while they are all resident. This puts every shared ID
   ahead of every expendable entry. Visit the final K from oldest to newest.
   New arrivals evict only expendable entries and the final order is exact.
3. Evaluate each remaining ID once outside the cache. Return the table
   values in input order. Each evaluation corresponds to an ordinary miss
   on that same ID. The argument also applies after a direct prefix.

## Limits and checks

At most K IDs and results persist. Temporary tables grow with the number of
distinct IDs. Splitting a batch can take extra list space proportional to
the batch length. Service order can change.

The timing thresholds are heuristics. For K = 2, an expensive `abcabc` can
enable scratch for `aabbcc`. The second batch already has only one miss per
distinct ID. Building its table can make it slower.

```sh
python3 -B check.py
python3 -B check.py --extended
```

The checks cover work per ID, boundary order, both timing decisions, exact
answer types, empty pages, caller edits and reuse of a single input list.
For K from one to three, the extended run checks every word of length up to
six over four IDs with more than K distinct IDs. It tries every initial
cache order drawn from those IDs plus one outside ID.
