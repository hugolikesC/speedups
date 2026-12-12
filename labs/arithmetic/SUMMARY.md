# Testing a rounding tolerance with 64 low bits

Suppose two large fixed-point integers are multiplied and the last `n` bits will be discarded. How far does the product lie from the nearest multiple of `2**n`? If the caller just needs to know whether that distance reaches a tolerance, a short multiplication can often settle the question.

For a small tolerance on 12 pairs of 131,072-bit integers, the exact test took **1.17 µs per decision**. A second exact method that already avoids most of the product took **260.58 µs**. That gives a **223×** speedup for these inputs. Each pair had one positive and one negative factor. The measurements used process CPU time on arm64 macOS with CPython 3.15.3 and the standard library.

## Why a short product can settle the test

Call the distance to the nearest multiple of `2**n` the value `D(n)`. The function `distance_at_least(a, b, n, T)` returns whether `D(n) >= T` for the product `a*b`. Its greatest possible distance is `H = 2**(n-1)` for positive `n`. The distance to the nearest midpoint between multiples is `H - D(n)`.

Pick a smaller nonnegative exponent `k`. Every multiple of `2**n` and every midpoint between two such consecutive multiples is also a multiple of `2**k`. The nearest point in that finer grid must be at least as close as either of those two sets. Hence

```text
D(k) <= D(n)
D(k) <= H - D(n)
```

Both bounds can be useful. If `D(k) >= T`, the answer is true. If `D(k) >= H - T + 1`, the answer is false. The extra unit keeps equality on the true side. Computing `D(k)` only requires the bottom `k` bits of each factor. Negating either factor leaves the distance unchanged.

Consider 16 and 32. Both end in four zero bits, yet their distances to the nearest multiple of 64 are 16 and 32. At a tolerance of 24, they give opposite answers. The low four bits alone cannot settle it.

For `T = 2**47 + 39`, the low 64 bits resolved all twelve decisions. For a wider tolerance the code can estimate a narrow band of the smaller product with a rigorous error bound. When that test cannot decide, the original method bounds a band at the full modulus width. If the interval still straddles the decision boundary, ordinary integer multiplication gives the exact result.

## How much it helps

The table shows medians in microseconds per decision over seven trials. The two methods ran in alternating order on the same 12 pairs. The baseline uses the full-width band and the same fallback. Complete products independently checked every timed answer outside the measurement.

| Tolerance | Baseline | With low bits | Early decisions |
|---|---:|---:|---:|
| `2**47 + 39` | 260.58 | 1.17 | 12 true |
| `2**16384` | 246.67 | 35.83 | 12 true |
| `H - 2**34` | 248.17 | 7.08 | 12 false |
| `H // 3` | 248.58 | 248.00 | 0 |

The middle threshold showed no useful gain. Correlated inputs can also produce a small residue that leaves the answer unresolved. An inconclusive check adds work, and difficult cases can take longer than direct multiplication. The running time depends on the data. If every bit of the product is needed, ordinary multiplication is the appropriate operation.

There is no table to construct or persistent cache to warm. Timed calls include sign handling, mask construction, the short product and any fallback. Generating the 12 input pairs from a fixed seed took a separate median **670 µs**. Producing fresh operands can therefore cost more than evaluating the test. The measured speedup applies to arithmetic on integers already in memory.

## Reproduce

From this directory with Python 3.10 or later and assertions enabled, run

```sh
python3 -B check.py --only modular --json
python3 -B bench.py --only modular --full --json
```

Find the `modular.guarded_vs_low` rows. Times are in nanoseconds. The field `fixture_setup_ns` covers all 12 pairs, `screened` counts early decisions and `accepted` counts true answers. [More measurements](BENCHMARKS.md) include short quotients, leading products and ratio sorting.