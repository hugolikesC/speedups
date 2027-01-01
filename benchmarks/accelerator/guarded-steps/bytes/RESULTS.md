# First use on new files of bytes

**On the million-byte source sample, ByteStep beat the faster of two Python commands on all twelve new programs, twice on each system.** The Python commands took about 3.5 times as long on macOS and 8.9–9.4 times as long on Debian. The primary double-speed test passed on both. The separate tenfold test failed on both. A dedicated C executable had the lowest total on both platforms.

[Try ByteStep](README.md) · [4,000-character account](SUMMARY.md) · [Decisions](PLAN.md) · [Mac tables](TABLES.md) · [Debian tables](linux/TABLES.md) · [Mac observations](measurements) · [Debian observations](linux/measurements)

## What changed

The [earlier range command](../first-process/native/hybrid/binding/ordinary/command/RESULTS.md) generated inputs inside the calculation. A byte scan takes its input from a separate file. ByteStep reads both files and builds a checked implementation for the requested function in that process. It keeps no application code or profile between calls.

| New panel J | Bytes | Better Python ms | ByteStep ms | Fast C ms | Better Python / ByteStep |
| --- | ---: | ---: | ---: | ---: | --- |
| Mac, source | 1,000,000 | 49.06–50.46 | 14.06–14.32 | 12.40–12.42 | 3.52, 3.49 |
| Mac, uniform | 1,000,000 | 51.64–53.59 | 14.67–15.20 | 13.74–14.47 | 3.53, 3.52 |
| Mac, tiny | 64 | 33.38–36.33 | 10.34–12.24 | 8.36–10.07 | 2.97, 3.23 |
| Debian, source | 1,000,000 | 19.33–20.06 | 2.14–2.17 | 1.06–1.12 | 9.40, 8.90 |
| Debian, uniform | 1,000,000 | 23.59–23.90 | 2.84–2.89 | 1.76–1.80 | 8.43, 8.16 |
| Debian, tiny | 64 | 5.14–5.38 | 0.39–0.44 | 0.25–0.27 | 13.04, 12.15 |

The time is from launch to exit, including reading the file and returning the answer. Each number in the time columns is a mean of twelve job medians, with a range across the two passes. Ratios use sums of medians in pass order. Each Python result uses the better of the original and an independent alternative for that job. Unchecked C was built in advance for each file, with its input validated using checked C first. Generic installation is excluded. Filesystem caches were uncontrolled.

## How much came from the new algorithm?

We disabled both shortcuts in the same binary to compare against always compiling a checked native loop. On the source sample, four of twelve new programs used tables. The times below start with the bytes in memory and charge both methods for reading the supplied function, building their representation and formatting the answer.

| System | Files and route | Forced compiler ms | Automatic ms | Ratio by pass |
| --- | --- | ---: | ---: | --- |
| Mac | Four tables | 1.59–1.72 | 0.832–0.833 | 2.07, 1.90 |
| Mac | Eight native loops | 2.28–2.32 | 2.25–2.31 | 1.00, 1.01 |
| Debian | Four tables | 1.35–1.58 | 0.763–0.811 | 1.77, 1.95 |
| Debian | Eight native loops | 1.93–1.98 | 1.95–2.01 | 0.98, 0.99 |

Across all twelve files on this clock the improvement over forced compilation was 15–17% in speed on the Mac and 11–16% on Debian. The eight native files include the cost of unsuccessful analysis and ordinary timing variation. Attributing the full Python comparison to the tables would overstate their impact.

The [terminal character counter](unseen/j1.py) reduced the input to byte frequencies, saving at least 4.94× in calculation time against forced compilation on both platforms. The [escape scanner](unseen/j3.py) used a two-state table and could be slower. On tiny jobs the ready Python control won all twelve twice on both systems. It has almost no preparation left. A [Unicode decoder](unseen/j6.py) also shows the value of a good library. Python's existing decoder handled the source sample much faster than the new scan with inputs already in memory.

## Why the shortcuts are valid

1. The [reader](scan.rs) extracts one trusted byte loop. The checked interpreter validates its integer operations and paths. Inputs of 256 bytes or less can use that interpreter directly.
2. Starting at 16,384 bytes the [table builder](tables.rs) looks for running totals. Each such variable can only change by an addition or subtraction at most once per byte. Its old value must not influence any other expression, branch or next state. Other fields describe the control state. A field overwritten with each new byte whose only reads are literal equality tests can use equivalence classes, restoring the actual last byte before returning.
3. Enumerate all 256 byte values at every reachable control state, up to eight states and a work limit. Record the successor and the change in each total. The minimum and maximum changes, extended to include zero, bound all prefixes for this file length. Check those bounds in wider integers. Any unproved bound, invalid speculative operation or oversized state set sends the original scan to the ordinary checked compiler.
4. Count transitions and combine their contributions using wide intermediate arithmetic. One-state scans can use four banks of byte counts. When every state has an identical successor for each byte, adjacent pairs suffice. A column can be omitted only when every row keeps its state and every contribution is zero. The sparse scan may visit additional neutral bytes. It must never omit a relevant one.
5. The [native loop](jit.rs) uses the original arithmetic emitter with an unsigned byte load guarded by the slice length. Its index and pointer cannot be assigned by a Python expression.

## Scope and replay

We [froze the candidate](https://github.com/hugolikesC/speedups/commit/d77ffb20) after development on I and before reading [panel J](https://github.com/hugolikesC/speedups/commit/9720632a). A separate AI contributor wrote J. Some problems resemble earlier tasks, including line endings and signed samples. The files test transfer to other implementations within a restricted language. The sample uses real public source bytes, but the functions and uniform inputs are synthetic. A source file is a convenient workload for many scans and is not representative of every application.

All 2,592 positions per platform corresponded in program, input, method, result and selected route. Each run used a new process. Debian 13 ran on the same physical Apple Silicon Mac in a two-CPU virtual machine. The OS, Python and C toolchains, scheduling and filesystem differed. See [reproduction instructions](README.md), [the verifier](audit.py) and [differential tests](check.py). The native test build also checks the sparse reader on every adjacent byte pair, different alignments and control states.
