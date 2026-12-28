# Byte inventory

Each byte records one stock slot. Code 0 means vacant, codes 1–15 are priority items, and codes 16–255 are other items. `scan(data)` returns a tuple of 16 counts in code order. `merge(left, right)` adds corresponding counts, so splitting a document anywhere preserves the answer.

`cases(seed)["byte-inventory"]` gives `(scan, merge, documents)`. A local seeded generator creates 64 complete snapshots. After the initial inventory, it shuffles 34 unchanged polls, 14 single corrections, 6 rounds of 2–6 scattered corrections, 3 insertions and 3 deletions of 1–1024 slots, 2 contiguous batch replacements and 1 reload. Initial and reloaded inventories have 65,536–98,303 slots. Fresh slots are vacant with probability 1/4, priority with probability 1/4 and otherwise drawn from the other codes, uniformly within each group.

```python
from workload import scan, merge, special

engine = special(scan, merge)
first = engine.apply(bytes([0, 1, 1, 15, 16, 255]))
second = engine.apply(bytes([0, 1, 15, 16, 255]))
assert first == (1, 2) + (0,) * 13 + (1,)
assert second == (1, 1) + (0,) * 13 + (1,)
```

## How an update works

The specialist keeps the last snapshot and its immutable tuple. It scans the first snapshot and reuses the tuple on exact equality. For equal lengths above 8192 bytes it discards identical aligned 4096-byte blocks, then compares the remaining fragments in 256-byte pieces. Shorter inputs start with the finer pass. A pass stops and retains its input pair if differing blocks, charged at full width, cover at least half its input.

For different lengths it skips matching blocks at both ends, first at 4096 bytes and then at 256 bytes, without letting the two ends overlap. Every skipped pair contributes equal counts. The specialist subtracts the retained old counts and adds the retained new counts. If the two retained lengths together reach the new length, it scans the new snapshot directly.

For old and new sizes m and n, k = 16 codes and d bytes counted after filtering, time is O(m + n + k·d), with d = n on a full scan. A duplicate can still require a linear comparison. Retained space is O(n + k) and temporary space is O(m + n) in the worst case. Dispersed corrections or several shifts can force a full scan. The subtraction rule relies on this inventory's count semantics.

Run `python3 -B check.py` in this directory with CPython 3.10 or newer. The checks cover both seeds 1 and 2, arbitrary byte values, split points, interleaved engines and previously returned answers.
