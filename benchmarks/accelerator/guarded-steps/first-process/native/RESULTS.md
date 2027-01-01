# A first native answer to a new rule

**StepRun won 176 of 176 comparisons against the faster Python control at eight and one million ticks.** Each comparison represents one program, length and seed, using medians of three launches. The eight new programs yielded 4.10–4.92× overall on the primary million-tick test. None reached 10× on both passes. The broad tenfold test failed.

[4,000-character report](SUMMARY.md) · [Plan](PLAN.md) · [All ratios and losses](TABLES.md) · [Records](measurements) · [Compiler](compiler.rs)

## What a new program costs

Here are averages per file for the eight programs withheld during development. Each range spans two seeds. The launch timer covers a complete invocation of the already-installed tool. All figures are milliseconds.

| Ticks | Better Python | StepRun | Prebuilt checked C | Prebuilt unchecked C | Better Python / StepRun |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 33.17–36.16 | 11.18–12.67 | 8.69–9.13 | 9.07–9.12 | 2.85–2.97× |
| 1,000,000 | 112.50–112.97 | 22.86–27.56 | 19.04–19.79 | 17.93–21.50 | 4.10–4.92× |
| 10,000,000 | 734.90–735.36 | 91.71–96.45 | 68.68–73.67 | 63.04–67.79 | 7.62–8.01× |

Prebuilt C already knows the rule and usually wins. When the user supplies a new rule at launch, StepRun also completes the translation. Charging one fresh translation and compilation to the unchecked C route gives StepRun an advantage of 6.70–7.16× at one million ticks. The [build tables](TABLES.md) show exactly which times were added. Generic tools were already installed. Their installation time would matter to a first-time user.

At ten million ticks, the [snack stand](applications/e3.py), [drift detector](applications/e5.py) and [cursor](applications/e7.py) each crossed 10× against the best Python solution on both passes. In the [conveyor](applications/e1.py) and [sowing game](applications/e6.py), a Python control can skip repeated work. These two losses reverse the perfect win count at shorter lengths. No conclusion here extends to arbitrary programs.

## Try the command

Use a trusted checkout with a recent Rust toolchain. All measurements used Rust 1.100.1, CPython 3.15.3, Apple Clang 21.0.0 and an arm64 Mac. From this folder run the following.

~~~sh
cargo build --release --locked
./target/release/steprun ../transfer/d6.py 17 11
~~~

The output is `(1052, 56)`. The command reads a limited language of integer updates. It never runs Python code from the file. Use the [rule format](../RESULTS.md#rule-limits) and trusted text. The native [reader](reader.rs) and [compiler](compiler.rs) check syntax, scope, arithmetic and the width of the returned tuple. The code uses one function with a fixed output buffer, checked arithmetic and direct native branches. A local interval bound can eliminate an unnecessary overflow test. A zero divisor or an actual overflow fails the command. Counts range from zero to 100 million, with at most 4,096 visited syntax nodes and another limit on count times the number of nodes in the step. This experimental compiler is intended for small local rules.

## Reproduce

~~~sh
cargo test --release --locked
rustc --edition 2021 --test reader_test.rs -o reader_test
./reader_test
python3 -IBS -bb generate.py ./target/release/steprun --cases 256
python3 -IBS -bb audit.py verify
~~~

The tests include 8,820 signed arithmetic comparisons with wider integers, short circuits, simultaneous field changes and interval checks. The separate [generator](generate.py) produced 224 exact answers and 32 expected arithmetic failures. The [audit](audit.py) reconstructs both Python answers, every order, translated C source hashes, build records and all 2,880 timed launches using the [frozen sources](compiler.sha256). It does not recreate elapsed times. `audit.py tables` skips the Python answer replay.

To record new observations use `python3 -IBS -bb collect.py main 1 scratch ./target/release/steprun`. Repeat with pass `2` and group `long`. The Python comparison and audit execute the trusted study files. Do not supply untrusted fixtures. The [independent C translator](ccontrol.py) is for these prevalidated inputs only. Unchecked arithmetic can be undefined on other data. The results cover synthetic workloads on a shared Mac with potentially warm files and operating system libraries.
