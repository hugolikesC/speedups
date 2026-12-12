# Counting and weighing records across many filters

Here, rows have 32 yes-or-no fields. Each filter lists fields that must be true and others that must be false. The result gives a count and a weight sum for all matches and for matches in each of several overlapping groups. The useful workload is a stream of new questions about the same records.

**On 32,771 records, a fresh batch of 96 filters took 901 microseconds of CPU time in C++17 and 14,265 in Python.** That is a 15.83× speedup with both indexes prepared. The filters each required three fields and excluded eight. There were two overlapping groups in addition to the full collection, giving 288 count and sum pairs. The weights occupied 24 bit planes.

Both implementations ran on deterministic synthetic data. The Python reference already used packed integers, intersections and population counts. The native scan used 382,880 additional bytes of packed input in this example. Output arrays and Python objects cost extra.

## How it works

Store each field as a mask with one bit per row. A required field contributes its mask. An excluded field contributes the complement within the row universe. Their intersection selects the matching records. An empty filter selects every row.

A weight plane marks all rows where a particular binary digit of the weight is one. To sum the weights of a selection, intersect it with each plane, count the set bits and multiply by that digit’s place value. A plane set on every row contributes a constant times the count. Switching the order of summation gives the exact integer total.

The native scan takes one call per batch. It works in blocks of up to 64 words of 64 bits, reusing each filter result across groups. For dense selections it counts contiguous words plane by plane. With at least two variable planes and at most one selected row per 24 words in a block, it skips empty words when summing. This matters when many conditions must hold at once.

## When preparation pays

The [recorded measurements](native/native.tsv) give median CPU microseconds over seven trials on arm64 with CPython 3.15.3 and Apple Clang 21.0.0. Packing is the one-time extra work for the native backend. The two query columns use a fresh batch. Both paths validate its column indices and return Python tuples.

| Case | Rows | Filters | Packing | Python | Native |
|---|---|---|---|---|---|
| Rare matches, 24 weight planes | 32,771 | 96 | 1,352 | 14,265 | 901 |
| Dense matches, 12 weight planes | 8,192 | 128 | 753 | 3,405 | 451 |
| Unit weights | 4,096 | 192 | 652 | 478 | 286 |
| Tiny, unit weights | 64 | 4 | 350 | 4.125 | 11.391 |

For the rare filters, adding the packing and query medians gives 2,253 microseconds, about 6.33× faster than Python alone. The unit-weight case with 4,096 rows needs about four batches to recover packing. On 64 rows, Python won even after preparation. These estimates exclude compilation, initial library loading, data generation and building the common Python masks. Local hardware and filter density affect the crossover.

Weights must be nonnegative. The native binding checks that the sum over all rows is at most 2⁶⁴ − 1. The Python path supports larger integers. A direct row oracle checked 33,351 count and sum pairs per implementation, including word boundaries, overlapping groups and the maximum allowed total.

## Reproduce

Use Python 3.10 or later. The optional native comparison needs a C++17 compiler on macOS or Linux.

~~~sh
python3 -B check.py
python3 -B bench.py
cd native
out=$(mktemp -d)
if [ "$(uname -s)" = Darwin ]; then export SDKROOT="$(xcrun --show-sdk-path)"; fi
c++ -std=c++17 -O3 -Wall -Wextra -pedantic -shared -fPIC bitgroups.cpp -o "$out/bitgroups.so"
python3 -B check.py "$out/bitgroups.so"
python3 -B bench.py "$out/bitgroups.so" --trials 7
~~~

For numeric ranges and threshold rules see the [Python examples](README.md). The sorted range index benefits broad intervals, while binary search followed by a short scan won on narrow ones.