# Exact signed-byte dot-product search

Use Python 3.10+ and a C11 Clang or GCC toolchain on macOS or Linux. From the directory containing `int8/`, run

```sh
python3 -B int8/run.py --check-only
python3 -B int8/run.py --bench-only
```

Omitting the flag runs both. The first index in a Python process compiles all three kernels into a temporary directory, loads the library, and removes the files. For standalone C, build [topk.c](topk.c) with `-std=c11 -O3` and include [topk.h](topk.h).

```python
from int8 import Int8Index, pack

idx = Int8Index([[1.5, -0.25], [0.25, 0]], exponent=-2)
assert idx.search([0.25, -0.5]) == [(0, 8), (1, 1)]
queries = [[0.25, -0.5], [1, 0], [1, 1], [0, 1]]
assert idx.search_many(queries, k=1) == [idx.search(q, k=1) for q in queries]
data = pack([-1, 2, 3, 0])
assert Int8Index.from_packed(data, 2).search([1, 1], k=1) == [(1, 3)]
```

Each component must equal an integer code in `[-128,127]` times a shared `2**exponent` (default 1 for the scale). The encoder checks the exact integer ratio of float inputs and rejects off-grid values, infinities and overflow. Immutable bytes already represent signed two's-complement codes. The packed constructor reuses one row-major buffer. All rows and queries have the same positive dimension. Ranking uses exact code dot products. Multiply returned integer scores by `2**(2*exponent)` in exact arithmetic for original units. Per-row scales, rounded inputs and cosine ranking are outside this contract.

`search(query, k=10)` returns up to k pairs in decreasing score order, breaking ties by smaller zero-based row ID. A size-k heap keeps the worst retained item at its root. A new row displaces it exactly when its score is strictly larger since all older rows win ties. Moving each successive worst item to the end sorts the result in place. The scan needs O(k) total output storage, constant auxiliary space and O(nd + n log(k+1)) worst-case time for n rows of dimension d.

`search_many(queries, k=10)` returns the same lists in query order. The Python wrapper packs the batch contiguously with O(batch × (d + k)) temporary space. The arm64 batch kernel holds a 4 × 4 tile of partial scores in registers. Four row vectors and four query vectors supply sixteen dot updates. Every query still visits rows in order and has its own heap. Leftover queries use single scans. Setting `grouped=False` uses the same native call and packed buffers with independent scans throughout.

## Bounds and verification

The maximum absolute product is 16,384. C rejects dimensions above `INT64_MAX/16384` and overflowing storage sizes. The portable loop widens operands before multiplication and sums at most 65,536 products per signed 32-bit partial sum. On arm64 with the compiler's dot-product feature, SDOT accumulates at most 262,144 elements in four lanes per chunk. Each lane therefore has absolute sum at most 2³⁰. Horizontal reduction widens to 64 bits, and chunks accumulate in 64 bits. For dimensions 16 through 262,144, the grouped loop reuses each query vector across four rows. An incomplete final vector reads the last 16 in-bounds elements and zeros the overlapping query lanes. Larger dimensions use the chunked loop. Other compiler targets use the portable path.

[run.py](run.py) compares all backends with an independent signed-byte decoder, Python integer sums and full sorting. It covers every one-coordinate product, cutoff ties, every grouped tail length, chunk boundaries, invalid arguments and scores outside signed 32-bit range. Both the SDOT build and forced portable fallback passed 3,267 single-query comparisons, 2,464 batch comparisons and 84 wide-boundary checks. To select the fallback for a local test, prefix the check command with `CC='cc -U__ARM_FEATURE_DOTPROD'`.

## Example measurement

One shared arm64 host. Query times are medians in µs per query over seven rounds of four fixed packed queries, k=10, rotating execution order. They include Python calls and result materialization. All paths use the same packed data, heap rule and `-O3`. Scalar disables compiler vectorization. Portable permits automatic vectorization. SDOT runs four separate calls, loop combines those calls in C, and tile shares loads within the batch.

| Rows × dimension | Scalar µs | Portable µs | SDOT µs | Loop µs | Tile µs | SDOT / tile | Loop / tile |
|---|---:|---:|---:|---:|---:|---:|---:|
| 128 × 384 | 24.91 | 5.51 | 4.95 | 3.54 | 3.29 | 1.50× | 1.08× |
| 2,048 × 127 | 119.20 | 24.48 | 9.60 | 8.04 | 6.29 | 1.53× | 1.28× |
| 4,096 × 384 | 659.16 | 36.52 | 31.60 | 30.67 | 16.19 | 1.95× | 1.89× |
| 2,048 × 1,536 | 1,206.55 | 80.40 | 57.31 | 56.64 | 24.65 | 2.33× | 2.30× |

Compilation and loading took 1,678 ms. Constructing from signed-byte row views in table order took 0.091, 0.793, 1.832 and 1.126 ms. Binding existing packed matrices took 1.17, 1.54, 2.96 and 3.00 µs. Construction from 128 × 384 boxed Python integers took 1.345 ms. Startup can dominate short workloads. These measurements vary with system load and CPU.
