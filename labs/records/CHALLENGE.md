# Search a whole batch for a rare field

A parcel manifest with 3,072 distinct records took **1.23 ms** for 16 queries including setup with `Packed`, compared with 3.38 ms for `PrefixBatch` and 1.54 ms for a coarser index. Searching four common fields on the same manifest favored `PrefixBatch`. On 192 rows with a three-byte header, native search won even after paying to assemble every row.

Run in this directory with Python 3.10+ and the standard library.

```sh
python3 -B challenge.py
python3 -B challenge.py --sweep
```

## Why packing is exact

```python
from challenge import Packed

batch = Packed("bin/", ["ab", "", "cd", "abc"])
assert batch.find("/ab") == [3, -1, -1, 3]
assert batch.find("bc") == [-1, -1, -1, 5]
```

[Packed](challenge.py) concatenates the tails without separators and records each end offset. The example produces `abcdabc`. Its first `bc` straddles two rows and must be rejected.

First search the header. If it misses, let `k` bound how many pattern units can come from the header. A crossing using `q` header units needs the last header unit at pattern position `q − 1`. Taking the largest such `q` before the final pattern unit gives a safe bound. Up to eight short prefix checks can tighten it. Every actual match must now contain `pattern[k:]` entirely within one tail.

A native search finds that suffix in the packed buffer. Binary search maps its position to a row, skipping empty tails. Reject suffixes that extend beyond the row. For a crossing, verify the missing prefix against the header and the beginning of this tail. A rejected crossing advances just one unit so overlapping hits survive. Once the implied start lies inside the tail, a bounded native search resolves all remaining candidates in that row. Candidate starts increase with suffix position, so the first verified hit is the earliest. Bytes and Unicode code points retain their original units.

`Pages` uses the same filter with one offset per 16 rows plus an end marker. It verifies entire candidate pages, using the lab's long-pattern algorithm where appropriate. Both indexes retain the original tails, add a contiguous copy and fall back to `PrefixBatch` when candidates become dense. Every method writes one position per row. Skipping searches cannot remove that cost.

## Local measurements

Times are median wall microseconds per complete query set on CPython 3.15.3, arm64. Setup starts with the common header and tails. Cold includes one setup and all queries. Warm starts with a built representation. Each column is timed separately over five shuffled rounds after warmup. Each sample averages three calls, or one for Flat above 256 rows. Results include output allocation. Input generation and equality checks are outside the timer.

| Case | Method | Setup | Cold | Warm |
|---|---|---:|---:|---:|
| Mixed | Flat | 449.29 | 62,790.21 | 62,642.50 |
| Mixed | PrefixBatch | 83.40 | 3,377.08 | 3,260.93 |
| Mixed | Pages | 184.12 | 1,542.03 | 1,344.57 |
| Mixed | Packed | 194.61 | 1,227.39 | 1,030.92 |
| Frequent | Flat | 534.42 | 17,601.42 | 17,145.88 |
| Frequent | PrefixBatch | 81.36 | 633.18 | 558.42 |
| Frequent | Pages | 179.00 | 764.82 | 576.10 |
| Frequent | Packed | 188.33 | 790.61 | 591.88 |
| Short | Flat | 5.89 | 33.99 | 28.08 |
| Short | PrefixBatch | 5.62 | 46.33 | 41.03 |
| Short | Pages | 11.18 | 71.04 | 59.47 |
| Short | Packed | 11.81 | 86.96 | 68.10 |
| Padded | Flat | 302.62 | 19,271.25 | 18,712.42 |
| Padded | PrefixBatch | 29.21 | 1,502.93 | 1,488.39 |
| Padded | Pages | 67.58 | 220.33 | 148.96 |
| Padded | Packed | 70.85 | 128.90 | 49.82 |

The mixed queries cover IDs, header crossings, depot codes, partial IDs and one absence. Each returns zero to 40 hits. Four frequent literals match every tail. The binary stress case has 1,024 distinct frames with variable padding. Each of eight patterns contains 4,095 zero bytes and a rare flag. Here the packed index gains 11.66× including setup against `PrefixBatch` and 1.71× against `Pages`. All inputs are synthetic. The default run checks 194,029 row positions per alternative against direct concatenation, including randomized Unicode, binary data, empty rows and spurious joins.

The sweep varies only header length and match count at 512 rows and three queries. With 0, 64 and 2,048 header bytes, warm `Packed` beat `PrefixBatch` at zero and 16 hits per query and lost at 64 and 512. With no header and 16 hits, packing won warm against Flat at 36.31 versus 48.33 µs but lost including setup at 71.28 versus 58.42 µs. These crossover points depend on the data, runtime and machine.

To estimate payback, divide the extra setup time by the warm saving per query set and round up. For the no-header example, that gives two sets of three queries. If warm searches also take longer, reuse alone cannot repay the setup cost.
