# Faster tolerance checks for a reused fixed-point coefficient

For a fixed-point gain reused across a batch, a short calculation can handle even a middle tolerance. The win depends on the coefficient, number of calls and bit width. Run `python3 -B challenge.py` beside `modular.py` with Python 3.10+.

The `grid` example uses synthetic gains near signed multiples of 1/256. The stored coefficient differs from that grid by an odd offset of up to 1,023 units in the last place. Each batch contains 32 signed inputs. The threshold is one eighth of the modulus plus 17.

## Measured costs

These are median CPU microseconds on arm64 macOS with CPython 3.15.3 at 16,384 bits. Five rounds used fresh seeded batches and randomized method order. Each column was timed separately.

| Method | Batch including input generation | Batch on resident data | Setup | Warm per item | New coefficient per item |
|---|---:|---:|---:|---:|---:|
| Direct multiply and mask | 1,811 | 1,696 | 1.281 | 52.805 | 115.656 |
| Existing threshold test | 582 | 441 | 0.219 | 13.312 | 22.375 |
| Remove powers of two first | 1,797 | 1,683 | 3.031 | 52.188 | 116.906 |
| Exact two-term expansion | 201 | 75 | 2.281 | 1.938 | 4.938 |
| Prepared expansion with bounds | 136 | 17 | 2.438 | 0.336 | 3.312 |

Both batch columns include preparation. Setup averages 32 builds per round. Warm timings reuse one plan for four passes. The last column uses separate resident pairs with a different coefficient for each call. It invokes the scalar function directly, reuses the common modulus for direct multiplication and rebuilds the other plans per item. Complete signed products independently check outputs outside timing. There are also 540 boundary checks per method.

The guard resolved all 160 products across five perturbed gains, with 114 true and 46 false. It was **5.77× faster warm** than the exact expansion, **1.48× faster** including input generation. At 4,096 bits the corresponding warm times were 0.320 and 0.680 µs.

## The bound

Use `test = prepared(a, n, T)` and call `test(b)` to check whether the distance of `a*b` to a multiple of `2**n` reaches `T`.

Write the coefficient as `q * 2**(n-32) + e`, choosing the nearest grid point. Negating a factor preserves circular distance, so take `e` and the input `b` nonnegative. When `e` fits in 32 bits, only the low 32 bits of `b` matter for the shifted term. The expansion multiplies the correction by the full input.

For the guard, scale by `S = 2**(n-64)`. Replace `b/S` in the correction by its floor. For positive `e` this moves the scaled product by less than `e`. Distance to the nearest multiple of 2⁶⁴ changes by at most that amount, even across a wrap. If the resulting distance exceeds `floor(T/S) + e` accept. At or below `floor(T/S) - e` reject. Otherwise use the exact expansion.

## Where direct execution wins

* Direct multiplication took 0.133 µs warm on 64-bit dense inputs and 0.203 µs on the 256-bit perturbed gains. The prepared route needed 0.547 and 0.297 µs respectively.
* In `edge`, every guard overlaps the threshold and forces expansion. The unguarded expansion took 2.203 µs warm versus 2.414 µs with the guard.
* Exact grid points delegate to the factored product. Dense coefficients at a middle tolerance delegate to the original function. Calling those paths directly avoids extra setup.
* For small or near-half tolerances the plan reuses a low-word test. On dense inputs the small test took 0.188 µs warm versus 0.781 µs scalar. With fresh coefficients it took 0.969 µs versus 1.094 µs. In `miss`, every absolute product is congruent to one modulo 2⁶⁴, so every low test falls back. Both methods took about 31 µs warm.

The [original measurements](SUMMARY.md) concern different 131,072-bit pairs already in memory. These batches measure a separate use case. Neither comparison supports a universal speedup.
