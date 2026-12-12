# Reproducing the integer measurements

Use Python 3.10+ with assertions enabled. In this directory run

```sh
python3 -B check.py
python3 -B bench.py
python3 -B bench.py --full --json
```

The optional native comparisons require C11 with unsigned 128-bit integers for `mod-c` and GMP 6 for `native`. With both available the two extended commands are

```sh
python3 -B check.py --native
python3 -B bench.py --native --full --json
```

Both entry points accept `--only FAMILY`. The identifiers are `bounded`, `prefix`, `ratios`, `batch`, `ranking`, `modular`, `mod-c` and `native`. Native builds use temporary folders. See [the setup notes](README.md) for compiler selection.

## Measurement conventions

Each method processes the same deterministic input values. The suites alternate the method order or rotate the starting method. They report median process CPU time per operation, using `time.process_time_ns` in Python and `clock` inside the GMP fixture. Generated integers, compilation, independent result checks and formatting are outside the timed loops. The arithmetic calls include sign handling, guards, conversions and any exact fallbacks. The batch and ranking tests include setup for each call.

Very fast and slow paths can use different repetition counts over the same data. This allows short operations to run for several clock ticks. Reported times include loop and call overhead. The JSON output gives the actual shape parameters where applicable. A ratio above one favors the bounded method. Below one the baseline won. These are local microbenchmarks. Worker scheduling, interpreter version, GMP tuning, CPU frequency and data distribution all influence the ratios.

* `bounded` uses two direct products for ordering and `(a*b)//d` for multiplication with division. The ordinary ordering case has inputs of equal bit length on both sides. Different signs or widely separated lengths are unnecessary for the speedup.
* `prefix` uses `(a*b) >> shift` for floors and an exact tie test after full multiplication for nearest-even rounding. The output-width labels describe high **bit positions** of the maximum product width, including possible leading zeros.
* `ratios` uses ordinary Python signed division, `divmod`, or quotient and remainder followed by a ties-to-even test.
* `batch` takes the faster median of a direct list comprehension and scalar calls to `scaled_ratio`. The reported time is per quotient, including construction of a reciprocal and result list on each call.
* `ranking` uses an exact fixed-point key `(a << 96)//b` followed by the same tie repair as the normalized method. A reported operation sorts one complete list. An independent adjacent cross-product comparison verifies the result.
* `modular` compares the short exact report with a full product after reducing the inputs, a low-bit mask, a reflection and extraction of both endpoint words. Regular cases use a modulus width equal to the operand width. For `modular.guarded_vs_low` both methods bound a band of the product. Only the new method first tests whether a smaller modulus can settle the threshold. The JSON records input generation separately as `fixture_setup_ns` for all pairs.
* `mod-c` compares two bounded modular reports. The baseline is the portable Python guard. The optional C timing includes conversion to bytes and construction of the Python result.
* `native` times `arithmetic_mul_shift` with two baselines. The full method uses GMP `mpz_mul` followed by `mpz_fdiv_q_2exp`. The prefix method keeps 32 guard bits beyond the requested width per operand and uses ordinary GMP operations to compute the endpoints of the product interval. An ambiguous interval requires a full product. The three methods rotate order, reuse scratch space, and operate on the same four pre-existing positive input pairs in a C loop. Each row excludes crossing a Python interface per call.

## Example measurements

The following are rounded medians from one full native-enabled run on arm64 macOS with CPython 3.15.3 and GMP 6.3.0. The modular Python rows use a follow-up run with separate setup timing and independent full-product checks. For the latter, run `python3 -B bench.py --only modular --full --json`. The unit is **microseconds per operation**. A product row gives the nominal bit length of each input. In multiply-divide rows the two factors have this length while the divisor has close to twice as many bits.

| Python operation | Input bits | Baseline µs | Bounded µs | Ratio |
|---|---:|---:|---:|---:|
| Product order, small | 256 | 0.308 | 0.640 | 0.48× |
| Product order, ordinary | 8,192 | 116 | 0.953 | 122× |
| Product order, ordinary | 131,072 | 9,428 | 0.967 | 9,753× |
| Product order, near tie | 131,072 | 10,141 | 10,185 | 0.996× |
| Multiply-divide, short answer | 131,072 | 4,779 | 0.901 | 5,304× |
| Multiply-divide, near one | 131,072 | 4,730 | 4,709 | 1.004× |
| Product, top 128 positions | 131,072 | 4,715 | 0.540 | 8,730× |
| Product, top 16,384 positions | 131,072 | 4,760 | 176 | 27.0× |
| Product, top 65,536 positions | 131,072 | 4,702 | 1,564 | 3.01× |
| Product, forced dense carry | 32,768 | 515 | 518 | 0.99× |
| Product, nearest even, mixed signs | 131,072 | 4,664 | 176 | 26.6× |
| Product, nearest even, exact ties | 32,768 | 118 | 6.65 | 17.8× |
| Scaled quotient, 53 fractional bits | 131,072 | 33.6 | 0.397 | 84.5× |
| Quotient with full remainder | 131,072 | 33.7 | 22.6 | 1.49× |
| Scaled quotient, small | 192 | 0.138 | 0.292 | 0.47× |
| Batch of 64, short, per quotient | 131,072 | 0.414 | 0.281 | 1.47× |
| Batch of 12, full width, per quotient | 81,920 | 3,541 | 2,072 | 1.71× |
| Single full-width quotient through batch | 81,920 | 3,513 | 3,582 | 0.98× |
| Modular distance summary | 65,537 | 1,590 | 136 | 11.7× |
| Modular distance summary | 524,288 | 41,155 | 1,005 | 41.0× |
| Modular summary, ambiguous | 32,768 | 506 | 569 | 0.89× |
| Modular threshold, small | 131,072 | 261 | 1.17 | 223× |
| Modular threshold, near half | 131,072 | 248 | 7.08 | 35.0× |
| Modular threshold, middle | 131,072 | 249 | 248 | 1.00× |
| Sort 192 ratios, small | 128 | 80 | 167 | 0.48× |
| Sort 192 ratios, ordinary | 131,072 | 9,945 | 197 | 50.5× |
| Sort 192 ratios, clustered | 4,096 | 3,338 | 3,370 | 0.99× |

In the optional modular C test the portable guard took 1,113 µs at 524,288 bits and the C path took 130 µs, a ratio of 8.56× including conversion of Python values. See [the threshold example](SUMMARY.md) for the separate low-bit shortcut.

## GMP leading product

The 262,144-bit GMP inputs give up to 524,288 product bits. Each row reports CPU microseconds and the speedup over each baseline, with the number of high positions requested in the first column.

| Positions and case | Full µs | Prefix µs | Header µs | vs full | vs prefix |
|---|---:|---:|---:|---:|---:|
| 128, ordinary | 537.50 | 0.0632 | 0.0294 | 18,271× | 2.15× |
| 32,768, ordinary | 409.00 | 27.41 | 26.41 | 15.5× | 1.04× |
| 131,072, ordinary | 400.00 | 207.00 | 195.25 | 2.05× | 1.06× |
| 262,144, direct path | 394.00 | 396.75 | 444.75 | 0.89× | 0.89× |
| 128, near maximum | 430.00 | 0.0421 | 0.0285 | 15,086× | 1.48× |
| 128, carry boundary | 443.50 | 442.25 | 492.75 | 0.90× | 0.90× |

Most of the largest speedup comes from asking for a short answer. For 128 positions the header multiplies just four high limbs of each already-resident positive input. That row used nine trials of 4 full, 8,192 prefix and 16,384 header calls per trial. It measures repeated operations on hot input data. The competing prefix implementation already avoids almost all full multiplications. The smaller 2.15× ratio isolates the additional benefit over that approach.

Near the maximum, the tighter strict endpoint resolves a possible carry. Near a true output boundary both shortcuts need the full product. Negative inputs can require a separate trailing-zero scan. No speedup here applies to a caller that needs the whole product. Small differences around parity should be treated as timing variation.
