# Reusing computations under a uniform shift

A job is `(operation, rows)` with a tuple of immutable byte strings. All
three functions return a tuple of complete results in input order. They
use the same application code and start each job with no cached answers.

| Operation | One row and its result | Effect of adding c to every byte |
|---|---|---|
| `rooms` | Half-open start/end pairs with start < end. Process bookings by start, breaking ties by input position. Assign the free room with earliest finish, then smallest ID, or open the next room starting at zero. Return room IDs in original booking order. | Ordering and availability comparisons are unchanged. |
| `stencil` | Row-major 8×8 grayscale tile. Return 36 interior bytes in row order, 255 where four times the center exceeds or equals the sum of its four axial neighbors plus 32, otherwise 0. | Both sides increase by 4c. |
| `toll` | Row-major 6×6 grid of costs. Return the minimum sum on a right/down path from top left to bottom right, including both endpoints. | Every path visits 11 cells, so the optimum increases by 11c. |

`direct` runs the solver on every row. `strong` uses a dictionary of exact
rows, solving each distinct row once. `optimized` keeps that fast path.
On an exact miss it subtracts the row minimum through a byte translation
table, then looks up the normalized bytes in a second dictionary. There is
no wraparound because each element is at least the minimum. Equal keys
therefore differ in their original form by precisely one constant offset.
The empty schedule has offset zero. Only the toll result needs adjustment.

```python
from trial import optimized

rows = (bytes([2]) * 36, bytes([7]) * 36, bytes([2]) * 36)
assert optimized(("toll", rows)) == (22, 77, 22)
```

These three grids share one all-zero normalized key. The second result
adds 77 to the normalized cost. The last row hits the exact cache.

## Costs and limits

The optimized method builds a 512-byte translation ring per job. Each
normalized lookup scans for a minimum and hashes the key. Nonzero offsets
also require a 256-byte table slice and a translated row. For U distinct
inputs and P normalized lookups it keeps U exact entries and at most P
normalized entries. For rows of length L, additional discovery work is
O(256 + P(L + 256)) under ordinary dictionary costs. The solver calls
saved over exact memoization equal the number of normalized hits. Those
calls must outweigh key preparation, lookups, storage and cleanup.

After eight consecutive normalized misses, only every eighth new row is
normalized until a hit. Other new rows go directly to the solver and the
exact cache. This limits overhead on unrelated inputs but can delay reuse.
The rule assumes a known, exact shift law and immutable answers. Clipping,
variable path lengths or absolute scheduling deadlines can invalidate it.

`cases(seed)` generates three jobs with repeated templates, varying
offsets and occasional unrelated inputs. Only the resulting rows reach
the algorithms. The adverse job draws fresh schedules throughout.

Run `python3 -B check.py` in this directory with Python 3.10+. It prints
the seed, case and solver counts for direct, strong and optimized. It
checks both seeds, retained answers, all three-booking schedules on four
ticks, threshold boundaries and exhaustive path costs on additional grids.
