# Exact percentiles over many windows

A response time log may have thousands of overlapping windows of interest. Sorting each slice separately processes the same samples over and over. [RangeIndex](../speedups/ranges.py) builds a wavelet matrix once and follows a short path through it for each query. The samples stay in their original order. The results are exact, even for duplicate values and wide signed integers.

~~~python
from speedups import RangeIndex

ticks = [12, 8, 8, 150, 16, 90, 2]
table = RangeIndex(ticks)
assert table.median_low(0, 4) == 8
assert table.kth(1, 6, 4) == 150
assert table.count_less(2, 7, 16) == 2
assert table.count(1, 6, 8, 90) == 3
~~~

Positions start at zero. The interval `[start, stop)` excludes the stop position. Negative offsets and reversed windows raise `IndexError`. The rank in `kth` starts at zero too. An empty window has no valid rank. Frequency queries on empty windows give zero. For an even number of observations, `median_low` takes the lower middle value. A nearest-rank 99th percentile for a nonempty window of length `m` uses rank `(99*m + 99)//100 - 1`. There is no interpolation.

## Run on a text file

[window_stats.py](../examples/window_stats.py) reads integer observations from a file and any number of windows from a second file. Each query has a start, an exclusive stop and an integer percentile from 1 through 100. The output has one integer per line in query order.

~~~sh
printf '12\n8\n8\n150\n16\n90\n2\n' > samples.txt
printf '0,4,50\n1,6,99\n3,7,25\n' > windows.csv
python3 -B examples/window_stats.py samples.txt windows.csv
~~~

This prints 8, 150 and 2 on separate lines. The example loads both files into memory. Add `--numpy` for signed 64-bit samples and a large batch of queries.

## Optional array acceleration

Install the extra with `python -m pip install '.[numpy]'` to use NumPy 2 or later. Both builders make the same packed data. You can build with NumPy and query with ordinary Python or the reverse. Pick a scalar call for one rank and a batch for many ranks.

~~~python
import numpy as np
from speedups import RangeIndex

table = RangeIndex.from_numpy(np.array([12, 8, 8, 150, 16, 90, 2]))
queries = np.array([[0, 4, 1], [1, 6, 4], [3, 7, 0]])
assert table.kth_numpy(queries) == [8, 150, 2]
~~~

The array builder accepts a one-dimensional integer or Boolean ndarray. The batch method takes a two-dimensional integer ndarray, one row per `(start, stop, k)`. Masked arrays and floating point inputs are rejected. An index represents a snapshot. Rebuild it if the samples change.

## How it works

Sort the distinct integers and assign a dense rank to each. At each level the next rank bit partitions the current order into zeros followed by ones, preserving relative order in both groups. A packed word stores the decisions for 64 consecutive positions. A prefix counter stores the number of one bits before each word.

The difference of two prefix queries gives the number of ones in a window. Subtract that from its length to count zeros. If the desired rank fits among the zeros, project both endpoints into the zero group. Otherwise project into the one group and subtract the zero count from the target rank. One decision per level reconstructs the answer. To count values below a threshold, add the entire zero group each time the threshold takes the one branch.

For `n` entries and `d` distinct integers the tree has `ceil(log2(d))` levels when `d > 1`. Each scalar query visits at most that many levels after validating bounds and locating any threshold. Construction sorts the distinct values and makes a linear pass per level. Packed routing buffers use roughly 12 bytes per 64 samples per level on common platforms for up to 32-bit counts, with a sentinel word at each level. The value table, Python objects and temporary construction buffers cost additional memory.

## Reproduce the comparison

~~~sh
python3 -B benchmarks/ranges.py --numpy
python3 -B benchmarks/ranges.py
~~~

The first implementation produced the table below. The [updated measurements](../benchmarks/ranges-v04.json) and [paired comparison](../benchmarks/README.md) cover faster selection for small batches and faster building for mixed data.

The [measurement file](../benchmarks/ranges.json) contains individual trials and checksums. With 32,768 integer durations and 1,316 distinct values, the routing buffers occupied 67,716 bytes. Wide windows crossed 8,266 to 24,433 observations. Short windows held 8 to 32 observations. Each method returned the same ordered list for the 50th, 90th and 99th percentiles in rotation.

| End-to-end median in ms | One wide window | 256 short windows | 256 wide windows |
|---|---:|---:|---:|
| Sort each Python slice | 2.692 | **0.271** | 793.705 |
| NumPy partition | 1.007 | 1.020 | 39.271 |
| NumPy histogram and cumulative count | **0.843** | 1.791 | 11.248 |
| Python index | 39.966 | 36.680 | 42.333 |
| NumPy index and batch | 6.578 | 6.121 | **6.713** |

Totals start with Python lists and include array conversion and index construction where applicable. Trials exclude generating the inputs and importing libraries. Warm timings in the JSON reuse built indexes or converted inputs. The histogram has an advantage here because values are nonnegative and bounded by 2,047. Its memory needs grow with the maximum value. The index uses the number of distinct values and can represent signed or very sparse measurements.

These are medians of five trials after a warmup, with shuffled method order, on one shared arm64 machine running Python 3.13.18 and NumPy 2.5.5. Small timing differences may be noise. Use direct selection for a one-off query and a simple sort for short windows. Measure the point where reuse pays on your own data.
