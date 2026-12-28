# Convert overlapping slices once

If a report needs many excerpts of the same immutable data, convert each covered position once and slice the converted blocks back into request order. This works when the whole request list is available and every row can be transformed independently.

```python
from trial import map_ranges

rows = (" a ", " b ", " c ", " d ", " e ")
requests = ((2, 5), (0, 3), (1, 3), (3, 3))
assert map_ranges(str.strip, rows, requests) == (
    ("c", "d", "e"), ("a", "b", "c"), ("b", "c"), ()
)
```

These requests cover five positions across eight output entries. The last request is empty. Endpoints follow Python slicing, including negative indices, omitted bounds and clipping.

## Three implementations

Each call takes `(operation, rows, requests)` and returns a tuple of result tuples. All fields are immutable. Converters must be pure and total on the full source. Equal input values must be interchangeable, and the caller must accept shared answers. No edits occur during a job.

- `direct` slices the input for each request and uses native `map` with the task's converter.
- `strong` compares total demand with the length of the smallest span containing all requests. If the span fits within demand, it converts that span once, including gaps, and slices the table. Otherwise it memoizes conversions by record value with a fresh `functools.cache`. This requires hashable records.
- `optimized` sorts nonempty intervals by start and extends each block while the next interval overlaps it. A gap ends the block. Every covered position belongs to one block, and each request fits in its own block. Original indices restore order. A lone request uses direct conversion. A block serving just one request is already the final tuple.

With `q` requests and `u` covered positions, the last method takes at most `O(q log q)` planning work and exactly `u` conversions. It holds `O(q)` metadata and temporary input and result tuples up to the largest block. Slicing still copies references for partial results. All methods include converter setup, result construction and cleanup. There is no persistent result cache.

## Workloads and checks

Run `python3 -B check.py` from this directory with Python 3.10 or later. The table gives converter calls for seed 1. The final column applies value memoization regardless of density.

| Job | Requests | Direct | Strong | Optimized | Value only |
| --- | ---: | ---: | ---: | ---: | ---: |
| Expand tabs around clustered diagnostics | 48 | 3,120 | 389 | 389 | 389 |
| Unpack accelerometer clips around alarms | 42 | 8,359 | 2,886 | 779 | 779 |
| Count inked pixels in print preview crops | 48 | 14,785 | 7,634 | 847 | 847 |
| Expand disjoint sections of repeated forms | 80 | 800 | 12 | 800 | 12 |

`tabs` uses eight-column tab stops. `packets` decodes little-endian records with a 32-bit tick, three signed 16-bit axes and an unsigned 16-bit status word. `ink` counts set bits in each 144-dot scanline.

The strong control uses value memoization on the text jobs and one dense table on the other two. Pure value memoization matches the conversion count on the first three but probes a cache for every requested row. Disjoint forms expose the opposite tradeoff. Twelve distinct lines recur at 800 positions, so position reuse saves nothing and still costs planning. These counts do not predict elapsed time.

The checks use seeds 1 and 2, a separate decoder, type and size checks, boundary cases and 4,096 ordered triples. They also verify the exact sequence of covered positions visited.
