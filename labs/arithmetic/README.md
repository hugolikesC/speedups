# Exact arithmetic for large integers and short answers

[What survives a stronger test of the 223× rounding result?](TRANSFER_SUMMARY.md) · [Measurements and reproduction](TRANSFER.md)

When a calculation needs the sign of a cross product, a short quotient, or the first few bits of a product, much of the integer multiplication can often be skipped. These functions keep enough digits to bound the answer. If the bounds allow different answers, the functions refine the calculation or use ordinary integer arithmetic.

[Read the short result and limitations](SUMMARY.md) or [see the timings](BENCHMARKS.md).

The default library uses Python 3.10+ and its standard library. All public results use integer arithmetic, including negative floors and ties to even. There are no prerequisites for running the Python checks.

## Quick start

Run from this directory.

```sh
python3 -B check.py
python3 -B bench.py
python3 -B bench.py --full --json
```

Use `--only bounded`, `--only prefix`, `--only ratios`, `--only ranking`, `--only batch` or `--only modular` to select a family in either runner. The benchmark checks results on the timed inputs. The separate check suite covers additional random and adversarial cases.

From the directory containing `arithmetic/`, import the functions directly.

```python
from arithmetic import compare_ratios, high_product, mul_div, sorted_ratios
from arithmetic import high_product_round_even, scaled_ratio, scaled_ratios
from arithmetic import scaled_round_even, distance_at_least, distance_words

x = (1 << 32768) + 851
y = (1 << 32768) - 11
assert high_product(x, y, 65408) == (x * y) >> 65408
assert mul_div(x, y, 1 << 65472) == (x * y) // (1 << 65472)
assert compare_ratios(x, y, 1, 1) == 1
assert sorted_ratios([(x, y), (1, 1), (y, x)]) == [(y, x), (1, 1), (x, y)]
assert scaled_ratio(x, y, 53) == (x << 53) // y
assert scaled_round_even(7, 2) == 4
assert high_product_round_even(-5, 1, 1) == -2
assert scaled_ratios([x, -y], y, 53) == [(x << 53) // y, -(1 << 53)]
assert distance_at_least(3, 5, 4, 1)
assert distance_words(3, 5, 4) == (1, 1, 1)
```

The direct expressions above are for checking the example. Production callers need only the bounded operation.

## Operations

| Function | Exact meaning | Useful inputs |
|---|---|---|
| `compare_products(a, b, c, d)` | Sign of `a*b - c*d` | Large factors with distinguishable leading products |
| `compare_ratios(a, b, c, d)` | Ordering of the two rational values, with either sign of denominator | Large ratios that would otherwise need cross products |
| `mul_div(a, b, d)` | `(a*b)//d` | Product and denominator have similar bit lengths |
| `high_product(a, b, shift)` | `(a*b) >> shift` | Only a short leading part is needed |
| `high_product_round_even(a, b, shift)` | Nearest integer to `a*b / 2**shift` with half ties to even | Fixed-point products with a short result |
| `scaled_ratio(a, b, shift=0)` | Floor of the exact ratio scaled by `2**shift` | Short fixed-point answers |
| `scaled_divmod(a, b, shift=0)` | Quotient and remainder after shifting the numerator or denominator | Quotient short enough for one correction |
| `scaled_round_even(a, b, shift=0)` | Nearest integer to the scaled ratio, with half ties to even | Fixed-point rounding |
| `scaled_ratios(xs, b, shift=0)` | Exact list of `scaled_ratio(x, b, shift)` for each input | Many numerators sharing a denominator |
| `sorted_ratios(pairs, reverse=False)` | Stable ordering of integer pairs by rational value | Many large ratios with distinct leading digits |
| `modular_high(a, b, bits, width=64)` | Top `width` bits of `(a*b) mod 2**bits` | Short windows near an internal bit boundary |
| `distance_words(a, b, bits)` | Bit length and leading and trailing 64-bit words of the distance from `a*b` to a multiple of `2**bits` | Large modular products where a short description suffices |
| `distance_at_least(a, b, bits, threshold)` | Whether that distance is at least an integer threshold | Comparing the residue with a tolerance |

All comparison functions return −1, 0 or 1. Division by zero raises `ZeroDivisionError`. The scaled operations move a negative shift to the denominator. For example, `scaled_divmod(a, b, -3)` is `divmod(a, b << 3)`. Both high-product functions require a nonnegative shift. Modular exponents `bits` must be nonnegative. Modular widths satisfy `0 <= width <= bits`. Short distances occupy both words of the result. `DistanceWords` is a named tuple with `bits`, `high` and `low` fields.

## Choosing an operation

* Use ordinary Python multiplication when the whole product is needed. Small operands frequently cost less with the direct expression.
* A short quotient or a leading product can be determined from short prefixes, even for very large positive operands. Signed normalization can involve a copy. An ambiguous boundary can still require full multiplication.
* A modular middle window can depend on digits across both operands. The portable implementation uses temporary byte arrays and reads a band of the product. Full fallback is possible near zero, a midpoint or an output-word transition.
* For thresholds close to zero or half the modulus, `distance_at_least` can decide using a much smaller modulus. The middle of the range usually requires the larger band.
* A shared denominator lets the batch function compute a reciprocal once. One very wide input can raise the cost for the whole batch. Its benchmark includes setup and uses the faster of ordinary division and scalar scaled division as the reference.
* The sorting benchmark compares two stable sorts with exact tie handling. The baseline also uses integer keys. A single timing operation in that row sorts the whole list.
* These operations have data-dependent running times. They are unsuitable for applications requiring constant-time arithmetic.

See [the arithmetic arguments](METHODS.md) for the exact bounds, sign conventions and fallback conditions. See [the benchmark notes](BENCHMARKS.md) for the comparison baselines and measurements.

## Optional native paths

Default checks and benchmarks run entirely in Python. On macOS or Linux, with a C11 compiler supporting unsigned 128-bit integers, run the optional modular band separately.

```sh
python3 -B check.py --only mod-c
python3 -B bench.py --only mod-c
```

[modular_words.c](modular_words.c) works on little-endian byte arrays. The C timing includes converting Python integers. The reference in this pair is the portable bounded method. To use the compiled function inside a process, import `native_words` from `arithmetic.modular` and use `with native_words() as distance:`. Compilation occurs once per context.

For C callers with GMP 6, [high_product.h](high_product.h) exposes `arithmetic_mul_shift(out, a, b, drop)`. Each argument except `drop` is an initialized GMP integer. The function writes the floor of the signed product divided by `2**drop` and returns 1 for a shortcut or 0 for a direct calculation. The nonnegative shift has type `mp_bitcnt_t`. Aliased output is supported. The projection requires 64-bit, nail-free GMP limbs and the 64-bit Unix data model. Other builds take the direct path. The fixture compares it with full GMP multiplication and a second implementation that computes just the leading bits with ordinary GMP operations. Each method receives the same operands.

```sh
python3 -B check.py --only native
python3 -B bench.py --only native
python3 -B check.py --native
python3 -B bench.py --native --full
```

The last two commands include both native paths and the Python suite. Native probes use temporary directories and require a compiler chosen by `CC` or `cc`. The GMP tests link with `-lgmp` by default. For a nonstandard installation set `GMP_INCLUDE` to the directory containing `gmp.h` and `GMP_LIBRARY` to the full shared library path. Compilation and fixture creation are outside the timed loops.
