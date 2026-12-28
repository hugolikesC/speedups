# Fixed-block snapshot reuse

`make(scan, merge)` returns an engine. Each sequential `apply(data)` takes a
complete `bytes` snapshot and returns the value of `scan(data)`. The callbacks
must be deterministic and satisfy
`merge(scan(a), scan(b)) == scan(a + b)` for all byte strings. Summaries are
immutable and opaque, including `None`.

```python
from engine import make

engine = make(lambda s: s.count(b"!"), lambda a, b: a + b)
a, b = b"!" * 1024, b"." * 1024
assert engine.apply(a + b) == 1024
assert engine.apply(b + a + a) == 2048
```

The engine checks the last snapshot for equality and scans empty input directly
on a miss. It looks up 16 KiB groups by exact bytes at any position. On a group
miss it looks up 1 KiB blocks the same way and scans only misses. Both tables
also accept shorter tails and gaps. Each level merges adjacent pairs in order,
carrying an odd final part forward. The parts partition the input, so the
callback law gives the whole answer even when a block moves or repeats.

To recover alignment after an insertion or deletion, keep the last group's
start plus the final block's offset modulo 1 KiB, expressed as a distance
from the document end. Translate this grid origin with the new end. At each
level, on a miss, probe the next full chunk on that predicted grid. If its
bytes occur in the table, consume just the intervening gap first. The next
iteration checks the chunk again. Each level can realign once per region.
Multiple shifts or unrelated edits can leave reusable ranges off the grid.

Each table has two generations. An older hit is copied into the recent
generation. When a new entry would overflow it, the recent generation replaces
the older one and a fresh recent generation starts. Each generation holds
256 blocks or 16 groups. Together the tables retain at most 544 records and
1 MiB of key bytes, plus dictionary overhead and callback values. The engine
also holds the last snapshot and answer. Eviction can remove useful matches.

For an input of n bytes, expected work outside callbacks is O(n + 1) with
ordinary dictionary lookup. At most n bytes go to `scan`. There are
O(1 + n / 1024) calls to `scan` and `merge` and O(1 + n / 16384) transient
summary references for fixed chunk sizes. Callback costs and summary sizes
depend on the application. Copying, indexing and merging can outweigh reuse.

Run `python3 -B check.py` from this directory with CPython 3.10 or newer.
