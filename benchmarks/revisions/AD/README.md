# Rolling ingest log

`cases(seed)["ingest-log"]` returns `(scan, merge, documents)`. Each of the
64 documents is a complete byte snapshot. A local seeded generator produces
rows with a record separator, an EVT or ACK tag, a serial number, a node and
two integer fields. Batches include four large bursts. Two rollbacks discard
the newest rows. When the log exceeds 110,000 bytes, rotation drops whole
rows from the front to keep roughly 70,000–90,000 bytes. Eight extra
snapshots end partway through an EVT marker.

`scan(data)` returns the number of literal `b"\x1eEVT|"` occurrences anywhere
in the bytes, followed by the first and last four bytes (or all available
bytes for each edge). A complete marker counts even in an unfinished row.
The marker contains its first byte only once, so occurrences cannot overlap.
At a join, every crossing match lies in the left tail plus the right head.
Each edge alone is too short for a match. `merge` adds these matches to the
two counts and clips the combined heads and tails back to four bytes.

```python
from workload import scan, merge, special

a, b = b"\x1eEV", b"T|"
engine = special(scan, merge)
assert engine.apply(a)[0] == 0
assert engine.apply(a + b) == merge(scan(a), scan(b)) == (1, b"\x1eEVT", b"EVT|")
```

The specialist implements this fixed summary directly. It retains the last
snapshot and its count. On exact append or tail truncation it counts the
changed suffix plus up to four preceding bytes. For rotation it tries one
32-byte prefix match in the old log and verifies the entire retained suffix.
It subtracts matches starting before the cut and adds matches ending in the
new bytes. Small logs, large drops, repeated prefixes or arbitrary edits can
lead to a full recount.

For old and new lengths `m` and `n`, scanning costs O(n), merging O(1), and
updating O(m + n) in the worst case. Even an append can compare the whole
old prefix. Rotation verification can temporarily copy O(m) bytes. Between
calls the specialist holds one snapshot and constant bookkeeping.

Run `python3 -B check.py` here with CPython 3.10 or newer. The checks use
seeds 1 and 2, a separate occurrence search, binary inputs, all three-piece
splits of short examples and interleaved forward and reverse replays.
