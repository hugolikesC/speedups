# Exact block anchors for byte snapshots

Call `make(scan, merge)` once and pass each complete `bytes` snapshot to
`apply`. The result is equivalent to `scan(data)`. Both callbacks must be
deterministic and satisfy `merge(scan(a), scan(b)) == scan(a + b)` for all
bytes, including empty strings. Summaries are immutable and may be `None`.

```python
from engine import make

engine = make(lambda b: b.count(b"\0"), lambda a, b: a + b)
left, right = b"a" * 1024, b"b" * 2048
assert engine.apply(left + right) == 0
assert engine.apply(left + bytes(512) + right) == 512
assert engine.apply(left + right) == 0
```

Here the two right-hand blocks move by 512 bytes and back. Both remain
exact matches at the end of each snapshot.

## How it works

1. Return the cached answer for identical bytes. Scan changed snapshots
   shorter than 512 bytes directly.
2. Match whole previous blocks from both ends without overlap. In the
   remaining interval, search for the entire middle block, then try blocks
   near the quarter points on failure. For one or two blocks try them in
   order. Use the first exact occurrence of a successful probe and recurse
   on the disjoint ranges on either side. Every `find` spends its window
   length from a shared allowance of four times the new byte length.
3. Fill unmatched gaps in order. A gap shorter than 512 bytes absorbs
   the next matched block, or the preceding block at the end. Divide each
   nonempty gap evenly into the nearest whole number of 1024-byte blocks,
   rounding ties up. This keeps blocks between 512 and 1535 bytes even
   after repeated one-byte edits.
4. A retained run maps old block indices to new ones by a constant shift.
   Reuse an entire reduction subtree only if one run maps all its leaves
   exactly onto the requested interval. Follow old splits when each child
   gets at least a third of the blocks, otherwise rebuild by halving.

Matched blocks and newly scanned gaps partition the snapshot in order.
Every subtree therefore summarizes its exact interval by the merge law.

## Bounds and limitations

For old and new lengths `m` and `n`, engine work is O(1 + m + n) excluding
callbacks. Probe lengths are bounded, total search width is at most `4n`,
and edge matching consumes blocks or stops. Central pivots and balanced
reductions keep stack depth logarithmic. Each new byte is scanned at most
once by the callback. With `k` output blocks there are at most `k - 1`
merges for `k > 0`.

Only the current snapshot, its block bytes and tree survive between calls.
Peak storage is O(1 + m + n) plus callback-owned summaries and workspace.
Repetitions, edits to all sampled anchors or exhausted search credit can
leave reusable bytes undiscovered. A full rescan plus matching and merging
can cost more than a direct scan.

## Replay

Run `python3 -B check.py` in this directory with CPython 3.10 or newer.
The checks cover shifted interior blocks, tree reuse, boundaries, repeated
patterns, edits with seeds 1 and 2, interleaved engines, unhashable opaque
values, nonempty `None` results and saved answers after engine destruction.
