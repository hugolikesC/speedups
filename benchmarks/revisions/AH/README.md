# Longest success run in an offline device log

Each byte records one self-test in chronological order. Zero means success.
Any code from 1 through 255 interrupts the run. The summary gives the total
test count, leading successes, trailing successes and longest success run.
An empty log gives `(0, 0, 0, 0)`.

`cases(seed)["device-success-run"]` returns `(scan, merge, documents)`.
A local seeded generator produces 55 complete snapshots. Six batches mix
single-record corrections, short deletions and backfills, reconstructed
sections, and retirement of old readings. One reconstruction replaces the
whole log. During each review a disputed fault splits a clean interval,
then deletion rejoins it.

```python
from workload import cases, special

scan, merge, documents = cases(1)["device-success-run"]
engine = special(scan, merge)
assert engine.apply(bytes([0, 0, 9, 0, 0, 0])) == (6, 2, 3, 3)
assert engine.apply(bytes(5)) == (5, 5, 5, 5)
```

## Computation

`scan` maps all faults to one delimiter and splits on it. The resulting
strings of zero bytes sort by length, including empty runs at the ends.
If there are no successes, all three run lengths are zero.
`merge` takes the maximum of both local records and the left tail plus
the right head. A leading or trailing run extends across the join only
when its entire original side passed.

The specialist caches one snapshot in blocks of 2,048 to 4,095 bytes,
with local and cumulative summaries. It matches whole blocks exactly from
both ends without overlap. It keeps the matched prefix totals, rescans
the middle, then folds in the matched suffix in order. A short nonempty
middle absorbs one neighbor before repartitioning. Smaller logs below
2,048 bytes are scanned directly and clear the cache.

For `n` bytes, scanning takes O(n) time and temporary space. Merging takes
O(1). Each update takes O(n) worst-case time and retains O(n) space.
During replacement the previous blocks may also be live. Even identical
logs require exact comparison. Distant edits can force a full middle scan.

## Replay

Run `python3 -B check.py` from this directory with CPython 3.10 or newer.
The checks compare both paths with a byte-by-byte reference on seeds 1
and 2, exercise split points and interleaved updates, and recheck saved
answers after both engines are gone.
