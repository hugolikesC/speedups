# Selective reuse in a fresh batch

`candidate.run(fn, items, key=None)` returns the ordered answer list and the
exact number of calls to `fn`. It requires Python 3.10+ and the standard
library. Supply a list and a pure deterministic operation with immutable,
shareable results. The keys are the items themselves or the results of a
pure total projection `key(item)`. They must be stable dictionary keys.
Equal keys must permit interchangeable results, including `None`.

```python
from candidate import run

rows = [{"v": i % 20} for i in range(1024)]
answers, calls = run(lambda r: sum(range(r["v"] * 50)), rows, lambda r: r["v"])
assert answers == [sum(range(r["v"] * 50)) for r in rows]
assert 20 <= calls <= len(rows)
```

Batches through 128 positions run directly. Larger batches time real calls
at the front. If reuse looks worthwhile, short blocks track hits, misses
and cost. Weak reuse can trigger a direct stretch and up to two retries.
For unprojected items, an exact slice match at a retry can recover a repeated
run across a stretch that was never indexed. Slow misses or distinct keys
sharing a hash can end the trial. Only equality justifies reuse.

Each position advances a single input iterator. Every first occurrence is
evaluated on its original item. A duplicate can use a prior answer or run
directly. No position is replayed, including when a block stops early.
Callback failures propagate. A short mapped block converts a callback's
`StopIteration` to `RuntimeError` to prevent silent truncation.

## Check locally

```sh
python3 -B check.py
python3 -B check.py --timings
```

The checks cover ordering, actual calls, input preservation, projected
records, collisions, changing costs and exceptions. Optional timings use
fresh generated lists, one warmup and 13 shuffled rounds per example.
They include selector and dictionary setup and exclude fixture creation.

In one run, 1,024 SHA-256 operations on 16 repeating payloads took a median
63.67 µs with selection, 64.33 µs with a dictionary and 297.25 µs directly.
With 1,024 unique payloads those times were 335.67, 377.00 and 295.38 µs.
Cheap lengths also favored direct execution. These examples show the tradeoff.
Timings and duplicate call counts can vary.

There is no guaranteed speedup. A cheap prefix can hide expensive repetitions,
and an expensive key or a sudden change can exhaust a block's time budget.
The cache and collision checks use space proportional to the number of
indexed keys. Joining a direct suffix may briefly need another list.
No cache or timing history survives a call.
