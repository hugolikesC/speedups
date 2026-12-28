# Process consecutive matches in packed records

A byte-range filter often selects many adjacent records. Project the
decision byte from each record, translate the column to zero or one, and
process whole stretches of ones. This works when a block operation has
exactly the same effect as visiting the selected records in order.

## Jobs

Each input is `(operation, data, low, high)`. The data is a complete
`bytes` buffer of fixed-size records. Bounds are inclusive integers with
`0 <= low <= high <= 255`. Field offsets start at zero.

| Operation | Record and selection | Complete result |
|---|---|---|
| `clear` | Four RGBA bytes, alpha at offset 3 | Image bytes with all four channels set to zero on selected pixels |
| `orders` | Eight bytes, warehouse bin at offset 4 | Selected order lines concatenated in original order, including duplicates |
| `cycles` | Two bytes, load at offset 0 and energy at offset 1 | Tuple of `(start, stop, energy_sum)` for every maximal selected interval, using zero-based sample indices and exclusive stops |

For example, the two adjacent loads 80 and 90 form one cycle. A load of
35 separates it from the final cycle, which ends at the buffer boundary.

```python
from trial import direct, strong, optimized

samples = bytes([10, 5, 80, 3, 90, 4, 35, 8, 100, 6])
job = ("cycles", samples, 80, 100)
assert direct(job) == strong(job) == optimized(job) == ((1, 3, 7), (4, 5, 6))
```

## Implementations

* `direct` tests each field as it visits the records.
* `strong` uses a strided slice and a fresh 256-byte translation table.
  `itertools.compress` selects pixel indices, complete 64-bit order words
  or sample indices. Adjacent selected sample indices form one cycle.
* `optimized` makes the same flags. A leading one and every zero-to-one
  transition start a run. When there is more than one run per 32 input
  records, it passes the flags to the strong implementation. Otherwise
  paired byte searches locate each maximal run. The consumers zero one
  contiguous slice, copy one block of orders or sum one energy column
  slice per run.

All calls include their own setup and return immutable results. The
native word operations assume four-byte unsigned ints and eight-byte
unsigned long longs. Zeroing whole pixels and reading and writing order
words in the same native byte order preserve the byte-level contract.

For N records and R selected runs, projection and run counting take
O(N) work. The run path uses at most 2R + 1 searches over disjoint
portions of the flags. Output writes and summing selected samples still
cost work proportional to their size. Temporary columns and flags take
O(N) space. Joining copied orders can also require another output-sized
buffer. The threshold is a heuristic. Dithered alpha values can force
the individual path after paying the extra counting pass.

## Replay

Run `python3 -B check.py` in this directory with CPython 3.10 or later.
The checks compare full answers with a row-wise reference, exercise both
sides of the run threshold, and verify saved results after later calls.
`cases(seed)` supplies a sprite, warehouse picking waves, a machine load
trace and a dithered texture. The first and last use the same operation.
