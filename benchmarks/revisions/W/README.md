# Reusing exact byte segments across revisions

`engine.make(scan, merge)` returns an independent engine. Pass a complete
`bytes` snapshot to `apply` for each revision. Its result is equivalent to
`scan(snapshot)`. Callbacks must be deterministic and satisfy
`merge(scan(a), scan(b)) == scan(a + b)` for every pair of byte strings.
Summaries are opaque immutable values and may be `None`.

```python
from engine import make

engine = make(lambda data: data.count(b"x"), lambda a, b: a + b)
assert engine.apply(b"x" * 4096) == 4096
assert engine.apply(b"x" * 2048 + b"!" + b"x" * 2048) == 4096
assert engine.apply(b"") == 0
```

## Matching and rebuilding

The engine caches the latest snapshot, its answer and two levels of exact
pieces. Blocks hold up to 512 bytes. Groups hold up to 6,144 bytes and
retain their blocks. An identical snapshot returns the cached answer.

1. Match whole groups at the prefix and suffix without overlap. In the
   middle, try the next group at the current offset. On mismatch, use
   `bytes.find` to look for up to four old groups in the next 30,720
   bytes. Take the earliest complete match, breaking ties by old order.
   Once per interval, a failed local search can extend across
   the remaining middle to recover a large shift.
2. If no match is found, skip the old window. Move the search cursor
   forward only as far as needed to align the remaining old pieces with
   the right boundary. Skipped new bytes stay in the gap to rebuild.
3. Repeat the same matching rule on blocks in corresponding gaps between
   matched groups, using a 2,560-byte local window. Scan uncovered bytes
   in blocks. Pack rebuilt blocks in batches of up to 12. At each level,
   combine adjacent pieces that fit together, including the block seam
   when joining groups.

Each hit certifies the full byte string of a piece. Matches and rebuilt
gaps partition the new snapshot in order. The merge law therefore gives
the whole answer, even when repeated text admits several alignments.
An empty snapshot uses `scan(b"")` unless already cached.

## Costs and limits

For old and new lengths `m` and `n`, work outside callbacks and peak
storage excluding summary contents are O(1 + m + n) with fixed sizes.
Local probes have bounded length and consume old pieces. Wider probes
cover disjoint gaps at each level, with at most four candidates per gap.
The cache retains O(1 + n) bytes and O(1 + n / 512) summary references
after a call. Compaction prevents a stream of tiny edits from leaving
arbitrarily many tiny adjacent pieces.

Greedy alignment can miss reuse after reordering or several large shifts.
A replacement can require scanning every new byte. Ordered left folds
can make callback work quadratic when merging copies a growing prefix.

## Replay

From this directory on CPython 3.10 or later, run `python3 -B check.py`.
The checks cover exact reuse, opaque summaries, independent engines,
saved answers, boundary cases and differential revisions with seeds 1 and 2.
