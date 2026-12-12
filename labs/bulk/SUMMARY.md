# Counting and scoring many groups of records

Suppose 32 yes-or-no columns describe a set of records. A filter requires some columns to be true and others false. For each filter, you need the number of matching records and their combined weight, both overall and inside several overlapping groups. The challenge is to answer a new batch of filters without repeatedly visiting every row or rebuilding the data.

In the strongest weighted example, **96 new filters over 32,771 records took 901 microseconds of CPU time** with the optional C++17 implementation. The Python reference took 14,265 microseconds. That is a **15.83× speedup after preparation**. The reference already used integer bit masks and population counts, so both implementations benefited from processing many records at once.

These are measured CPU times on deterministic synthetic data. Both implementations computed the actual answers. The reported gain concerns execution time. Packing the native input used 382,880 additional bytes in this example.

## Where the time goes

Store each Boolean column as a bit mask, with one bit per record. Intersection implements all the requirements of a filter. Store integer weights by bit position too. To get the total weight of selected records, count the selected bits in each weight plane, multiply by that plane's power of two and add. The calculation is exact.

The native implementation processes all filters in a single call. It intersects columns in blocks of at most 64 machine words and reuses that selection across groups. Dense blocks are counted one plane at a time. For a sparse selection the scan visits only nonempty words when adding the weights. The fastest case used 24 weight planes, three required columns and eight exclusions. With that many conditions, most words contribute nothing.

## When the setup pays

The [measurements](native/native.tsv) use seven trials on arm64 with CPython 3.15.3 and Apple Clang 21.0.0. These medians are in CPU microseconds. The fresh batch differs from the filters supplied during setup. Both paths check the new indices and return Python tuples. No previously computed answers are reused.

| Case | Rows | Filters | Packing | Python | Native |
|---|---:|---:|---:|---:|---:|
| Sparse, 24 weight planes | 32,771 | 96 | 1,352 | 14,265 | 901 |
| Dense, 12 weight planes | 8,192 | 128 | 753 | 3,405 | 451 |
| Unit weights | 4,096 | 192 | 652 | 478 | 286 |
| Tiny, unit weights | 64 | 4 | 350 | 4.13 | 11.39 |

Adding packing to one fresh batch gives 2,253 microseconds in the first case, about **6.33× faster** than Python alone. With 4,096 unit-weight records, about four batches were needed to repay packing. The tiny case was slower even after setup. Compilation, initial library loading, synthetic data generation and construction of the common Python masks are outside these estimates. Timings vary by machine and selection density.

Weights must be nonnegative. The native binding rejects total weight above 2⁶⁴ − 1. The Python fallback uses arbitrary-precision integers. A separate row-by-row oracle checked 33,351 count and sum pairs per implementation, including empty inputs, overlapping groups, word boundaries and the largest permitted total.

## Reproduce

From this directory, use Python 3.10 or later and a C++17 compiler on macOS or Linux.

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

For numeric intervals or rules such as “at least three of five checks passed”, see the [Python examples](README.md). The standard-library range index answered 48 broad, changing queries in 994 microseconds against 8,248 for sorted row scans and 1,593 for sorted bitsets. On narrow intervals, binary search plus a short scan won.
