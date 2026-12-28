# Incremental summaries with exact prefix and suffix matching

Call `make(scan, merge)` once and pass each complete `bytes` snapshot to
`apply`. The deterministic callbacks must satisfy
`merge(scan(a), scan(b)) == scan(a + b)` for every pair, including empty
strings. Results must be immutable and may be `None`. The editor keeps
merge order and never tests the values of summaries.

```python
from engine import make

first_three = make(lambda b: b[:3], lambda a, b: (a + b)[:3])
body = b"cat" + b"." * 8192
assert first_three.apply(body) == b"cat"
assert first_three.apply(b"42" + body) == b"42c"
assert first_three.apply(b"") == b""
```

## How it works

1. Find the longest common prefix, then the longest common suffix that
   fits in the remaining bytes of both snapshots. Each probe halves the
   unresolved interval using exact byte comparisons. For the final 256
   bytes or fewer, place the outside end at the most significant end of
   an integer. The highest set bit of the XOR locates the first differing
   byte from that end. Identical snapshots return the saved result.
2. An AVL tree stores lengths and summaries. Leaves cover at most 2048
   bytes. Each parent merges its children from left to right. For a change
   confined to one leaf, the editor can rebuild just its path to the root.
3. Otherwise keep whole subtrees inside the two matching ranges. If they
   cover `l` and `r` bytes, scan only `new[l:len(new)-r]` in blocks. Using
   a distance from the end preserves the suffix across length changes.
   Join the three pieces in order. Rotations preserve that order, so the
   callback law gives the whole-document summary at the root.

## Costs and limits

For shorter length `m`, matching uses O(log(m+2)) Python probes and
O(m) total byte work and temporary space. With block limit `B = 2048`
and `d` new bytes between the exact matches, at most `d + 2(B-1)` bytes
reach `scan`, including fragments at both cuts. The first snapshot is
scanned in full. Distant edits cause rescanning of the gap between them.

Adjacent leaves smaller than half a block are combined using `merge`.
Thus a snapshot of length `n` retains O(1+n/B) tree nodes and summaries
plus the current bytes. During a change both snapshots may be live.
For larger length `N`, rebuilding needs O(log(2+N/B) + d/B) node creations
and callback calls. Discarding an old tree can also release O(1+N/B)
nodes. Callback costs and summary sizes depend on the application.
Comparisons, allocation and merges can outweigh reuse for cheap scans.

## Replay

Run `python3 -B check.py` from this directory with CPython 3.10 or newer.
The checks cover small binary strings, block boundaries, shifted leaf
reuse, opaque summaries, AVL invariants, interleaved editors and saved
answers after destruction. Random revisions use seeds 1 and 2.
