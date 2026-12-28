# First minima with lazy block lookup

`make(spec)` accepts an immutable tuple of 1 to 2³¹ integers in [−10⁹, 10⁹]. Pass `apply` a tuple of bounds with `0 <= left <= right <= len(spec)`. Each half-open range returns its minimum and the first absolute index attaining it. An empty range returns `(None, None)`. The result tuple preserves order and duplicates.

```python
from engine import make

e = make((8, 3, 6, 3))
assert e.apply(((1, 4), (2, 4), (4, 4), (1, 4))) == (
    (3, 1), (3, 3), (None, None), (3, 1)
)
assert e.apply(()) == ()
```

Each engine memoizes up to 4,096 distinct bounds, clearing the memo before the next insertion. A miss of width at most 64 uses a direct lookup or a bounded scan with `min` and `tuple.index`.

For wider ranges, round outward to 32-item blocks, clipping the final block at the array end. Cache minima for runs of 2ᵏ blocks at any block offset. Compute each run on demand from its two halves. The longest power-of-two runs fitting at the two ends cover the rounded span. Overlap is harmless because lexicographic minimum on (value, index) pairs is idempotent and preserves the earliest tie.

If the rounded winner lies inside the query, it also wins the query. Otherwise, a matching value at the left endpoint wins immediately. If both tests fail, compare the two clipped edge scans and the cached or newly computed interior minimum. Width above 64 guarantees at least one interior block.

Let M = ⌈N/32⌉. Construction takes O(log(M+1)) time and space for empty rows. With usual dictionary costs, a batch of Q ranges costs O(Q + T) amortized for T newly built runs, including leaves. A cold wide lookup can take linear time in its width. Memo resets can discard frequently used bounds. The separate block index persists and can grow to O(M log(M+1)) entries. Recursion uses O(log(M+1)) stack space. Each reply uses O(Q) space.

Run `python3 -B check.py` from this directory with CPython 3.10 or newer. The checks compare against a left-to-right scan across boundary cases, memo resets and interleaved streams, then revisit saved replies after engine deletion.
