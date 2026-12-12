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
* `prefix` uses `(a*b) >> shift`. The output-width labels describe high **bit positions** of the maximum product width, including possible leading zeros.
* `ratios` uses ordinary Python signed division, `divmod`, or quotient and remainder followed by a ties-to-even test.
* `batch` takes the faster median of a direct list comprehension and scalar calls to `scaled_ratio`. The reported time is per quotient, including construction of a reciprocal and result list on each call.
* `ranking` uses an exact fixed-point key `(a << 96)//b` followed by the same tie repair as the normalized method. A reported operation sorts one complete list. An independent adjacent cross-product comparison verifies the result.
* `modular` compares the short exact report with a full product after reducing the inputs, a low-bit mask, a reflection and extraction of both endpoint words. Regular cases use a modulus width equal to the operand width.
* `mod-c` compares two bounded modular reports. The baseline is the portable Python guard. The optional C timing includes conversion to bytes and construction of the Python result.
* `native` compares GMP `mpz_mul` followed by `mpz_fdiv_q_2exp` with `arithmetic_mul_shift`. Both operate on pre-existing GMP integers through a C loop. These rows exclude crossing a Python interface on each call.

## Example measurements

One full run on arm64 macOS used CPython 3.15.3 and GMP 6.3.0. Values below are rounded medians. The measurement unit is microseconds per operation, so 1,000 µs is one millisecond. The table includes small inputs, ordinary large inputs and deliberately unresolved boundaries. Individual reruns can vary considerably.

| Operation | Input bits | Baseline µs | Bounded µs | Ratio |
|---|---:|---:|---:|---:|
| Product order, small | 256 | 0.464 | 0.958 | 0.48× |
| Product order, ordinary | 8,192 | 169 | 1.38 | 123× |
| Product order, ordinary | 131,072 | 11,929 | 1.19 | 10,020× |
| Product order, near tie | 131,072 | 13,515 | 13,755 | 0.98× |
| Multiply-divide, short answer | 131,072 | 7,745 | 1.70 | 4,556× |
| Multiply-divide, near one | 131,072 | 7,938 | 7,882 | 1.01× |
| Product, top 128 positions | 131,072 | 7,751 | 1.75 | 4,429× |
| Product, top 16,384 positions | 131,072 | 8,233 | 313 | 26.3× |
| Product, top 65,536 positions | 131,072 | 7,763 | 2,580 | 3.01× |
| Product, forced dense carry | 32,768 | 882 | 933 | 0.94× |
| Scaled quotient, 53 fractional bits | 131,072 | 54.9 | 1.07 | 51.2× |
| Quotient with full remainder | 131,072 | 52.8 | 37.6 | 1.40× |
| Modular distance summary | 65,537 | 2,402 | 197.5 | 12.2× |
| Modular distance summary | 524,288 | 72,879 | 1,879 | 38.8× |
| Modular summary, ambiguous | 32,768 | 761 | 858 | 0.89× |
| Sort 192 ratios, small | 128 | 106 | 237 | 0.45× |
| Sort 192 ratios, ordinary | 131,072 | 16,420 | 461 | 35.6× |
| Sort 192 ratios, clustered | 4,096 | 6,652 | 6,931 | 0.96× |
| Modular summary, portable guard versus C | 524,288 | 1,326 | 212 | 6.25× |
| GMP product, top 128 positions | 262,144 | 597 | 0.0303 | 19,681× |
| GMP product, top 131,072 positions | 262,144 | 654 | 324 | 2.02× |
| GMP product, carry fallback | 262,144 | 670 | 746 | 0.90× |

The largest ratios occur when the requested output contains very little of the full product. In the GMP top-128 case only a few high limbs of two already-resident positive integers are multiplied. A caller needing the full product cannot use that shortcut. The fast human-scale timing in the same experiment is for ordering or extracting short outputs, with no allowance for receiving or parsing the large input integers.

The full run above predates the addition of `batch`. A separate short run on the same host measured 0.781 µs per quotient versus 1.00 µs for the stronger scalar baseline on 64 inputs of 16,384 bits. At 4,096 bits with 12 full-width quotients, the corresponding measurements were 42.9 versus 60.7 µs. A single wide quotient took 74.0 versus 72.0 µs.
