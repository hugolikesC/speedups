# One native scan or two built-in counts?

This small experiment compares the [counter](../README.md) with two
built-in `bytearray.count` calls. It measures complete Python calls and
checks exact LF and TAB totals. It has no Git or application dependency.

## Run or verify

Use a local checkout, Python 3.10+ and a C11 compiler named `cc` on
macOS or Linux. Run from this directory. On macOS, if headers cannot be
found, first run `export SDKROOT="$(xcrun --show-sdk-path)"`.

```sh
work="$(mktemp -d)"
python3 -B bench.py --quick --out "$work/smoke.json"
python3 -B bench.py --out "$work/full.json"
python3 -B bench.py --verify "$work/full.json"
```

Choose a new output file each time. Only `--out` starts a build. Both
libraries and the test file live in a temporary directory. The quick
mode covers three small sizes per distribution and a smaller file with
shorter loops. Its records are labelled `quick` and serve as smoke tests.

`--verify` needs only Python and the matching text sources. It imports no
scanner, invokes no compiler, loads no native code and runs no trials.
It checks the record digest, source hashes, expected build options, data
digests, counters, iteration counts, complete schedule and positive
integer clocks. It cannot establish that a reported timing is authentic
or that a compiler produced the reported binary. There are no speed
thresholds.

## Inputs and comparisons

Full buffer cases use 64 B, 512 B, 2 KiB, 64 KiB, 1 MiB and 16 MiB.
Each size has two exact byte sequences. The mixed input repeats and
truncates a deterministic tile of 2,048 synthetic tab-separated access
log records. The all-LF input fills every byte with a newline, stressing
the maximum lane counts. Both are synthetic. The verifier computes
reference counts independently by weighting each matching position of a
tile by its number of appearances. SHA-256 covers all bytes of each input.

The three methods use the same reusable bytearray. The built-in control
binds `buf.count` once per trial and calls it twice per iteration with
10 and 9. Each native variant binds `Scanner.count` before the trial and
calls it once per iteration, including its argument checks and ctypes
boundary. The portable variant defines `SCAN_PORTABLE`. The default build
uses explicit NEON on supported AArch64 targets. The compiler can also
vectorize standard C, and both builds may select the same source path.

One trial scans the complete buffer
`min(16384, 33554432 // size)` times. All methods accumulate both answers
in Python. Each trial's two totals must equal the reference counts times
the iteration count. The input is hashed before and after the trials.

The file case uses the mixed distribution and 32 MiB plus 37 bytes. A
complete read verifies its digest before warmup. Each trial opens the
file in unbuffered binary mode, allocates a 64 KiB bytearray, reads into
it until EOF, counts only the bytes just read, and closes the file. This
includes the final short block. The control passes start and end bounds
directly to both counts. Each method makes one file pass per trial.
There is no cache flush. This tests repeated reads after warmup. The OS
controls page residency, so it does not measure cold disk performance.

## Order and records

Every case starts with one untimed trial of each method followed by
six measured rounds covering all method permutations. Each method
occupies each position twice. The starting permutation rotates by case.
Including the transition from warmup, each directed pair occurs once
at round boundaries and twice within measured rounds. Timing uses
`perf_counter_ns`. Fixture construction, hashing and answer verification
are outside the clocks. The compiler and scanner constructor are timed
separately, once per variant. These setup observations can depend on
build order and system caches.

The `scan-v1` JSON record stores the interpreter, host architecture,
compiler family and version, build options, selected backends, source
and binary digests. In `builds`, `ns` measures the compiler invocation
and `load_ns` measures constructing one scanner, excluding module imports.
A binary digest identifies that build and can vary across machines.

Each entry of `cases` has `kind`, `distribution`, `size`, `iterations`,
`block_size`, `sha256`, `counts`, `warmup` and `rounds`. Counts per scan
and accumulated totals use LF, TAB order. Every round stores the method
order and dictionaries of elapsed nanoseconds and totals. Warmup omits
the clocks. The method names are `builtin`, `portable` and `default`.
To report time per scan, take the median of a method's six trial times
and divide by `iterations`. Compare methods using the ratio of their
medians within one case. Keep the file and buffer comparisons separate.
