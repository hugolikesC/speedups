# When does a second range justify another index?

Suppose four packing lanes weigh parcels. Count the parcels from one lane during a time window whose weight errors fall within a signed interval. Time is sorted with ties. The errors arrive out of order. Both intervals include their lower bound and exclude their upper bound.

For **192 broad queries on 8,192 rows**, a two-digit bitmap index took **1.796 ms including construction**. It beat a binary bitmap index by 1.20× for the batch and 2.97× per query once built. The extra 203 µs of setup over binary planes would take about 72 broad queries to recover at these warm rates. Four requests favored the direct loop.

## Run it

```sh
python3 -B challenge.py
```

Use Python 3.10 or later in this directory. The script checks the medians, ratios and break-even arithmetic in [sample.json](sample.json). The original 147.21× figure compares a categorical count with direct scans. The mixed ratio of 5.64× includes setup. Specialized code won both comparisons. Here an extra numeric range makes the categorical bitmap shortcut inapplicable.

To use the specialized counter, supply rows in time order and rebuild after changes. The query tuple holds the lane, the two time bounds and the two error bounds.

```python
from challenge import METHODS

rows = [{"lane": "A", "t": i // 2, "delta": (5 * i) % 7 - 3} for i in range(12)]
build = METHODS["two digits"]
count, mask_bytes = build(rows)
assert count(("A", 0, 6, -1, 2)) == 4
```

## Broad windows on 8,192 rows

| Method | Build (ms) | Fresh 4 (ms) | Fresh 192 (ms) | Warm (µs/query) | Mask bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct time bisection | 0.002 | 0.867 | 46.370 | 238.964 | — |
| Cascade | 4.100 | 4.925 | 52.270 | 252.854 | — |
| Sorted time blocks | 1.072 | 1.097 | 2.667 | 7.974 | — |
| Shorter posting | 1.720 | 1.859 | 9.995 | 43.833 | — |
| Binary planes | 1.311 | 1.331 | 2.154 | 4.255 | 16,432 |
| Two digits | 1.514 | 1.526 | 1.796 | 1.432 | 288,676 |
| All prefixes | 3.827 | 3.841 | 4.116 | 1.260 | 2,565,277 |

Cascade copies and validates the input. It indexes lane and time, adds the unsorted error index for thin bands, and plans each count. Other methods trust the sorted input and exact field types. Direct execution bisects the original rows. The remaining methods split the rows by lane, preserving time order. Blocks sort errors within each chunk of about twice the square root of the lane size. The shorter posting method scans whichever interval contains fewer candidates, with a direct scan for tiny time windows.

## Compiling a comparison

Within a lane, shift the minimum error to zero. If the span exceeds 65,536 or 32 times the lane size, use sorted distinct ranks instead. Split each rank into two nearly equal groups of bits. Store a bitmap `H[q]` for rows whose high digit is below q and `L[s]` for rows whose low digit is below s.

The mask for ranks below (q, s) is `H[q] | (H[q + 1] & L[s])`. The first part accepts smaller high digits. The second adds the ties with smaller low digits. A cutoff beyond the final rank accepts the whole lane. XOR the nested masks for the two interval ends, intersect with the time window and count the ones.

Binary planes perform each comparison one bit at a time. The two-digit method builds all comparisons within a digit together. Extending a comparison mask P by one higher threshold bit gives `P & Z` for zero or `P | Z` for one, where Z marks rows with that bit clear. For span D this needs about √D masks per digit. Mask bytes charge each stored mask a full lane width rounded up to bytes. They exclude Python overhead, columns, keys and build temporaries.

## When another method wins

- One tick contains four rows. Direct execution took 0.236 ms for 192 queries against 1.657 ms for two digits. All bitmap methods scan windows of eight or fewer lane rows directly, so the warm times here measure that fallback.
- With a width-eight error band, the shorter posting took 0.927 µs warm versus 1.406 µs for two digits.
- With 256 rows, storing every distinct prefix won the broad batch in 0.223 ms versus 0.298 ms for two digits. Its mask space can grow quadratically.
- With 2,048 rows spread over 64 lanes, sorted blocks cost 0.510 ms for the broad batch versus 1.141 ms for two digits. Building masks for many small groups gets expensive.

The generated rows share each timestamp four ways. Four lanes have probabilities 1/2, 1/4, 1/8 and 1/8, except in the final test with 64 uniform lanes. Each error sums two independent uniform integers from −5,000 to 5,000. The broad windows cover at least half the timeline.

These are process CPU medians from five randomized rounds on CPython 3.15.3, arm64. Seed 5719 generates the data and requests. Seed 135 shuffles method and query order. Fresh times include setup and the first 4 or 192 requests. Warm times use a second pass. Timing excludes generation, answer checks and teardown. Every answer is checked against a literal scan, including its integer type. The broad, one-tick, small, thin-band and 64-lane batches returned 229,848, 213, 6,707, 372 and 2,681 total hits. The best choice depends on reuse, selectivity and memory.
