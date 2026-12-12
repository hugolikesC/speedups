# Static integer percentiles with a 64-way range index

Use this when many intervals share the same integer sample sequence. It returns
exact order statistics and counts. The portable C++17 kernel works with signed
64-bit samples. A standard-library Python wrapper owns the snapshots and
materializes Python integers. No network access or third-party Python package
is required to build or query it.

## Start here

Run these commands in this directory with Python 3.9+ and a GCC- or Clang-style
C++17 compiler on macOS or Linux. The output library path must be new.

~~~sh
python3 check.py
python3 native.py range_index.so
~~~

Load the compiled library once and keep the index for repeated calls.

~~~python
from native import Backend

backend = Backend("range_index.so")
samples = [12, -5, 21, 12, 7, 3]
tree = backend.index(samples)
samples.clear()
assert tree.kth_many([(0, 6, 2), (1, 5, 3)]) == [7, 21]
assert tree.kth(0, 6, 0) == -5
assert tree.median_low(0, 6) == 7
assert tree.count_less(1, 5, 12) == 2
assert tree.count(0, 6, 7, 13) == 3
assert (len(tree), tree.distinct) == (6, 5)
~~~

Only load a trusted local build. `temporary_backend()` is an alternative context
manager for experiments. It compiles once at entry and cleans up the temporary
library on exit. The benchmark reports this setup cost separately.

## Contract

- `backend.index(samples)` accepts integer iterables and ordinary one-dimensional
  integer buffers. The maximum sample count is 2³² − 1, subject to available
  memory. Values outside signed 64 bits are rejected.
- Each `(start, stop, k)` selects `sorted(samples[start:stop])[k]` with
  `0 <= start < stop <= n` and `0 <= k < stop - start`. Endpoints never wrap
  or clip. A bad interval or rank raises `IndexError`. Rows passed to
  `kth_many` must contain exactly three signed 64-bit integers. Out-of-width
  inputs can fail conversion before range checking. An empty batch returns
  `[]`. A failing batch produces no partial result.
- To request the nearest-rank p-th percentile for integer `1 <= p <= 100`,
  set `k = (p * (stop - start) + 99) // 100 - 1`. No interpolation occurs.
- `count_less` uses a strict threshold. `count` uses `low <= x < high` and
  returns zero if `low >= high`. Counts permit empty intervals, and threshold
  integers can lie outside signed 64 bits.
- A contiguous signed 64-bit buffer avoids per-element Python conversions.
  Use shape `(n,)` for samples and `(m, 3)` for queries. The wrapper also
  handles strided or byte-swapped 64-bit integer arrays and rejects masked
  arrays. Inputs are copied into private storage before the native call.
  Leave source buffers unchanged during copying. They can be mutated or
  released once the call returns.
- The index is immutable. Rebuild it after a data change. Python frees the
  native allocation when the object is collected. Copying an index returns
  the same object. Serialization of native pointers is disabled.

## Construction and correctness

1. Measure the spread by subtracting the minimum **after converting both
   operands to unsigned 64-bit integers**. The true distance is between zero
   and 2⁶⁴ − 1, so the unsigned result is exact even for the two signed extremes.
2. Replace values by their rank among the sorted distinct values. A small
   spread at most `min(65535, 4*n + 2048)` permits direct histogram remapping.
   For a larger spread use a stable byte-wise radix sort of sample positions,
   or comparison sorting below 512 samples. Only the monotone rank matters.
3. Read rank digits from most to least significant in base 64. Each level
   stores a byte per position, cumulative counts of all digits every 64
   positions, and one start offset per digit. Stable partition by that digit
   gives the next level's order. The final scatter can be skipped. With
   dense remapping and at most two digits, the histogram already determines
   all high-digit offsets. One pass emits both digit streams, avoiding two
   sample-length arrays of rank codes.
4. Let `C(d, t)` count occurrences of digit `d` before position `t`. Copy the
   previous checkpoint and scan at most 63 leftover bytes to recover the
   full count vector. Digit `d` occurs `C(d, j) - C(d, i)` times in `[i, j)`.
   Subtract the sizes of smaller groups from the requested rank until the
   selected group contains it. Stability maps the surviving range exactly
   to `[offset[d] + C(d, i), offset[d] + C(d, j))`. Repeating recovers every
   rank digit. The distinct-value table maps the result back to the sample.
   A strict count follows the threshold rank while summing smaller groups.

For `s` distinct values, let `L = ceil(log_64(s))`, with zero levels for zero
or one value. At most six levels are needed. After rank compression, building
takes `O(n L)` work and selection takes `O(64 L + 1)`, independent of interval
width. Strict counts add a binary search in the value table. `routing_bytes`
reports `L * (n + 256 * (floor(n / 64) + 2))` on the measured platforms. Add
`8*s` logical bytes for the unique values, vector capacity, allocator overhead,
temporary snapshots, and construction workspace to estimate actual memory.
This index trades extra routing space for fewer levels than a binary matrix.

## Reproduce the comparisons

~~~sh
python3 bench.py > local.json
python3 check.py --numpy
python3 bench.py --numpy --large --trials 7 > with-numpy.json
python3 bench.py --numpy --reference-index --large --trials 7 > full.json
~~~

Only the first command is dependency-free apart from a compiler. `--numpy`
uses an installed NumPy 2+. The last command additionally requires
`from speedups import RangeIndex` to work in that interpreter. Install the
sibling package or put the directory containing the `speedups` package on
`PYTHONPATH`. Optional NumPy controls are imported only when requested.

The deterministic workloads use 32,768 samples by default. The tick workload
draws 95% of samples uniformly in 0–255 and the rest in 256–2,047. The sparse
workload spans all signed 64-bit integers and forces both extremes into the
data. Wide windows cover one quarter to three quarters of the sequence.
Short windows contain 8–32 samples. Percentiles cycle through 50, 90 and 99.
`--large` adds a wide batch with four times the chosen query count.

- `_total` starts from ordinary Python lists and returns a Python list.
  Every build, conversion, validation and output copy needed for the batch is
  included. Single-query controls also try packing only the selected slice.
- `_buffer` starts with prepacked inputs and still pays the native snapshots.
  NumPy partition and histogram loops reuse the original query tuples.
- `_build` times construction alone, with the result checked afterward.
  `_reuse` starts with a ready index. Native reuse accepts ordinary rows or
  typed rows as indicated. The NumPy reference reuses a typed query array.
  Separate packing measurements are diagnostics and should not be added to
  totals.
- `compare.inc` supplies four independent C++ controls. They use a reusable
  `std::nth_element` workspace, one direct histogram, four striped histogram
  banks, or a dense prefix histogram at 512-sample boundaries. The latter
  adjusts its stride to keep its prefix table within 64 MiB. All histogram
  controls require an affordable value span and are omitted for the signed
  workload. Ordinary library builds omit the comparison kernels.
- Every measured answer is checked against Python sorting outside the timer.
  One warm-up is discarded, then methods run in shuffled order each trial.
  `timings.json` includes all samples in nanoseconds, medians, result hashes,
  setup times, and ratios to the fastest measured control in each category.
  Compilation, fresh dynamic loading and optional imports are separate from
  processing batches. Data generation and interpreter startup are excluded.

See [the measured summary](SUMMARY.md) for the observed wins, losses, and
where to begin on another machine.
