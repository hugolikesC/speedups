# Rolling windows with a shared middle

The job is `(kind, data, cuts, widths)`. Nondecreasing offsets divide one
immutable snapshot into n bins, from offset 0 to the end of the data.
Bins can be empty. Each width w in the nonempty queue is between 1 and n.
Return a tuple of rows in queue order. Row w contains the answer on
`[cuts[i], cuts[i+w])` for every start i from 0 through n−w. Repeated
widths retain their slots.

| Kind | Data | Answer |
| --- | --- | --- |
| `lines` | ASCII text divided into document fragments | Number of newline characters |
| `stock` | Tuple of signed stock changes grouped by day | Net inventory change |
| `peak` | Tuple of nonnegative integer levels grouped by audio frame | Maximum level, zero for an empty span |

The fourth workload queues short text selections without a common middle.

## Algorithm

Let a be the narrowest requested width and h = n+1−a. Every window
starts at or before cut h−1 and ends at or after cut a. When h ≤ a,
reduce that common middle once. Starting with its value, extend
leftward one bin at a time and store the results in start order. Build
the right extensions from zero, omitting the middle. For width w,
combine left entry i with right entry i+w−a. The two spans partition
the window. Coincident starts and ends allow one answer to fill all
slots. If h > a, use the strong control.

This works for exact associative, commutative reductions with identity
zero. In particular, maximum needs no inverse. The method requires
aligned windows on a fixed snapshot. Rounded floating-point sums and
patterns crossing bin boundaries need different handling.

For example, the common middle below contains 7 and 1. The left values
are (7, 5, 8) and the right extensions are (0, −5, −1).

```python
from trial import direct, strong, optimized

job = ("stock", (2, -3, 7, 1, -5, 4), tuple(range(7)), (5, 4, 6))
assert direct(job) == strong(job) == optimized(job) == ((2, 4), (7, 0, 7), (6,))
```

## Costs and controls

For N input units, m widths and Q replies, finding a takes m−1
comparisons. The shared path reduces 2h−1 disjoint spans covering N
units, combines 2h−2 edge values and makes Q final combinations.
Setup, slicing and output cost O(N+h+m+Q) overall. Two extension
tables use O(h) entries. Stock and peak tuple slices temporarily copy
up to the longest span in references. Text uses bounded searches.
The result holds Q values in m rows. No index persists between calls.

Direct evaluation uses built-ins on every window. The strong controls
use prefix totals per text fragment or per stock event, and a square-root
block index for audio. A whole block containing the global peak settles
a peak query immediately. Other queries scan up to two partial blocks
and the intervening block maxima. The shared path can lose on small
jobs, on windows barely wider than half the bins, or when a peak index
answers most queries immediately. Falling back still costs dispatch.

Run `python3 -B check.py` in this directory with CPython 3.10 or later.
It compares all rows for both generated suites and additional small jobs
including empty bins, repeated widths, reversed order and uneven blocks.
