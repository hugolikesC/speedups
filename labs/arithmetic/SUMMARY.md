# An exact threshold test using the low 64 bits of a large product

Does a product land within a tolerance of a multiple of a power of two? For example, a fixed-point calculation may need to check how close a discarded remainder is to zero or to a rounding boundary. The answer can be a single bit even when the factors each have hundreds of thousands of bits.

On 12 pairs of 131,072-bit signed integers, a small threshold took **1.17 µs per decision**. An optimized method that already skips most of the multiplication took **260.58 µs**. That is a **223×** speedup on this particular input set. Both implementations return an exact Boolean. These are measured process CPU times on arm64 macOS using CPython 3.15.3, with no native extension or simulation.

## Why a smaller modulus works

Let `D(n)` be the distance from the product `a*b` to the nearest multiple of `2**n`. The function `distance_at_least(a, b, n, T)` tests whether `D(n) >= T`. The largest possible distance is `H = 2**(n-1)`.

For any smaller exponent `k`, every multiple of `2**n` is also a multiple of `2**k`. So is every midpoint between consecutive multiples of `2**n`. The distance to the nearest multiple of `2**k` gives a lower bound on both distances.

```text
D(k) <= D(n)
D(k) <= H - D(n)
```

This gives two useful stopping rules. If `D(k) >= T`, return true. If `D(k) >= H - T + 1`, return false. The extra unit preserves equality. In the small-threshold example, `T = 2**47 + 39`. Testing the lowest 64 bits of each factor resolved all twelve cases. The check also works on negative products because negation preserves distance.

For wider thresholds the function can compute a lower bound using a band of the smaller product. If that bound is inconclusive, it proceeds to the original method, which bounds the relevant band of the full-width product. If an interval still overlaps the decision boundary, ordinary integer multiplication gives the answer. A finite benchmark measures the cost of those branches. The inequalities establish correctness for arbitrary integer inputs.

## Where it pays

The table gives median microseconds per decision over seven trials, alternating the order of the two methods on the same 12 pairs. Each input pair included one positive factor and one negative factor by design. The baseline uses the full-width band and the same exact fallback. Independent complete products checked every timed input outside the measurement.

| Threshold | Baseline | With low bits | Early decisions |
|---|---:|---:|---:|
| `2**47 + 39` | 260.58 | 1.17 | 12 true |
| `2**16384` | 246.67 | 35.83 | 12 true |
| `H - 2**34` | 248.17 | 7.08 | 12 false |
| `H // 3` | 248.58 | 248.00 | 0 |

Middle thresholds show essentially no gain. Correlated factors can also make the small residue misleadingly close to zero. Inconclusive checks add work, and a difficult case can be slower than direct multiplication. Callers needing every product bit should multiply directly. Running time depends on the data.

There is no table to build or cache to warm. The timed call includes sign handling, mask creation, the low product and any fallback. Generating the 12 input pairs from a fixed seed took a separate median **670 µs**. A workload generating fresh operands for every test could spend more time producing inputs than answering the question. This benchmark measures arithmetic on integers already in memory.

## Reproduce

From this folder, use Python 3.10 or later with assertions enabled.

```sh
python3 -B check.py --only modular --json
python3 -B bench.py --only modular --full --json
```

Look for `modular.guarded_vs_low` rows. Times are in nanoseconds. `fixture_setup_ns` covers all 12 pairs, `screened` counts early decisions and `accepted` counts true answers. The checks also cover signed inputs, exact equality, powers of two, zero residues and adjacent thresholds. See [the full results](BENCHMARKS.md) for leading products, division and sorting, including cases that lose to ordinary arithmetic.
