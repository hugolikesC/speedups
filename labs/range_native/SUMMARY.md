# Exact percentiles across overlapping windows

Suppose you keep a time series of response times and need the median, 90th percentile and 99th percentile over many different intervals. Sorting each slice is easy, but the same observations appear in one window after another. This experiment builds a read-only index once and answers each query by looking up a few short tables. It works for arbitrary intervals on the same sequence, including intervals chosen after the index was built.

## What changed

Replace each distinct integer by its position in sorted order. A small value span permits a histogram. Large spans use a byte-wise radix sort of positions, with a comparison sort for small inputs. Computing distances in unsigned arithmetic allows the least and greatest signed 64-bit values to appear in the same input.

Read these positions as base-64 numbers. At each digit, record how often each of the 64 possibilities has appeared after every 64 samples. To recover the counts for a window, start from the checkpoints before its two ends, scan at most 63 remaining bytes per end and subtract. If the first group contains 20 items and you want the 23rd, skip that group and ask for the third remaining item. A stable partition keeps items in their original relative order within each group, so the surviving interval is again contiguous at the next digit. Repeat until the exact original value is known.

The test series had 1,316 distinct ticks, so two digits sufficed. The initial histogram gave all the starting positions needed to write both digit streams in one pass. This saved two full arrays of temporary rank codes. The wrapper also packs long Python lists in bulk with the standard library and takes private snapshots of typed buffers.

## What the stopwatch showed

These are medians of seven shuffled trials on macOS arm64 with Python 3.13.18, Apple Clang 21 and NumPy 2.5.5. Each total starts with Python lists, builds any required index and returns a list of exact answers. The 32,768 samples are shared across the windows. Wide intervals contain one quarter to three quarters of the series. Each measured answer was checked against independently sorted slices outside the timer.

| Workload | Native index | Fastest measured alternative |
| --- | ---: | ---: |
| 1 wide tick query | 0.393 ms | 0.256 ms, slice histogram |
| 256 short tick queries | 0.428 ms | 0.194 ms, Python sorting |
| 256 wide tick queries | 0.490 ms | 0.567 ms, blocked histogram |
| 1,024 wide tick queries | 0.647 ms | 1.182 ms, blocked histogram |
| 256 wide signed queries | 1.486 ms | 4.784 ms, NumPy index |

The strongest dense control stores prefix histograms at 512-sample boundaries. The index was 1.16× faster for 256 wide queries and 1.83× faster for 1,024. On the 256-query tick batch, a four-bank direct histogram took 1.861 ms, the NumPy index took 3.072 ms and native partitioning took 25.076 ms. On sparse signed data the dense histogram was infeasible. The native index beat the NumPy index by 3.22× there.

## Costs and checks

For 256 wide tick queries, packing the sample list alone took 0.301 ms. Starting with typed buffers cut the native total to 0.195 ms, including private copies. Querying an existing index with typed rows took 0.067 ms. The tick index used 328,704 bytes of routing data against 67,716 for the binary NumPy reference, before symbols and workspace. The fresh build and library load took 692 and 224 ms respectively, outside batch totals. Compile once and reuse the loaded backend. Direct methods won the single-query and short-window cases.

Run `python3 check.py` and `python3 bench.py` in this folder with a C++17 compiler. Tests cover 20,500 selections across 572 arrays, counts, invalid inputs and snapshot independence. With NumPy 2 and `speedups.RangeIndex` available, run `python3 check.py --numpy` and `python3 bench.py --numpy --reference-index --large --trials 7`. See `timings.json` for individual measurements and `README.md` for the API and limits.
