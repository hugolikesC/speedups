# Do arbitrary pairs of bytes benefit from a native scan?

This study compares [BytePair](README.md) with direct built-in calls. It
tests five deterministic materials and repeats the first with both targets
equal. The goal is to find which cases repay the cost of calling native
code. We have already seen results for LF and TAB. These new inputs are
synthetic, and the cutoff of 2,048 bytes is fixed before the full study.

## Inputs

| Distribution | Target integers | Content |
|---|---|---|
| `csv` | 44, 34 | Comma and quote in product records with quoted fields, embedded commas and doubled quotes |
| `paths` | 47, 46 | Slash and dot in POSIX paths with nested folders and extensions |
| `jsonl` | 123, 58 | Opening brace and colon in nested JSON sensor reports |
| `raster` | 0, 255 | Black and white in an 8-bit grayscale gradient with clipped ends |
| `text` | 32, 10 | Space and LF in UTF-8 pickup notes |
| `csv_equal` | 44, 44 | Comma twice in exactly the same input as `csv` |

The [generator](study.py) creates a tile of 1,024 records for each text
material or 256 × 256 pixels for the raster. It repeats and truncates the
tile to each exact size. A prefix can end inside a record. Counts are raw
byte frequencies and do not require decoding, CSV parsing or interpreting
the contents. Each case records the input SHA-256 and the two expected
counts. A separate scalar tally weights each tile position by its number
of appearances. The harness hashes each actual input before and after use.

## Four methods

* `direct` uses a bound `bytearray.count` for each distinct target.
  When targets are equal it counts once and returns the total twice.
* `builtin` constructs a BytePair with no library.
* `portable` uses the local C11 build with `-DSCAN_PORTABLE`.
* `default` uses the local C11 build with its default architecture
  selection, including explicit NEON on supported AArch64 builds.

All three BytePair configurations use two built-in counts below 2,048
bytes, including equal targets. At or above this length the configured
libraries count both targets in one pass. The compiler can vectorize
ordinary C. The two builds may use the same source path on some hosts.

## Work and timing boundaries

The full study has 24 cases in the material order above. Each material
has three buffer cases followed by one file case. All four methods use
the same bytearray for a buffer case. An entire trial includes binding
the count method, the Python loop, every call and accumulating the
totals. The direct control avoids the wrapper and its input validation.
The buffer sizes and complete scans per measured trial are fixed.

| Buffer bytes | Iterations |
|---:|---:|
| 512 | 8,192 |
| 65,536 | 256 |
| 1,048,576 | 16 |

File trials each read the same 8 MiB plus 733 bytes once. Each clock
includes opening and closing the file, allocating one 1 MiB block,
unbuffered binary reads into that block, counting the filled prefix and
summing both totals. The short final block exercises the built-in path.
BytePair uses `count_file` and the direct control performs equivalent
reads. Fixture creation and the initial digest read precede all clocks.
No system caches are flushed. These are repeated local file reads after
priming, with no guarantee of physical page residency.

A new process measures the two compiler invocations once each, portable
then default. In `builds`, `ns` covers launching `cc` through completion.
The compiler banner, input preparation and library hashing are outside
those clocks. For each material `setup_ns` records one constructor per
BytePair configuration in builtin, portable, default order. This includes
binding the requested library. The first portable construction can also
pay for importing ctypes. Importing the BytePair module is outside the
constructor clocks. The same objects serve all cases for that material.
Later constructions can reuse loader and interpreter state. These single
observations describe setup costs in that order only.

For each case, `warmup` records one complete scan or file pass per method,
including its elapsed nanoseconds. This is the first pass on this input,
after setup and hashing. It is separate from the eight measured rounds.
Do not compare an unscaled multiple-iteration total to the one-pass time.
Each measured trial in `rounds` has exactly `iterations` complete scans.
Every observed total must agree with the independent counts multiplied
by that trial's scan count. The checks occur after the timer stops.

The eight measured orders are permutations of the four methods. Each
method occupies each position twice and every directed pair appears
twice as adjacent methods within a round. Method labels are permuted
again by case. Over the full 24 cases each permutation of the labels
is used once. Each case's warmup uses its last measured order.

Use the median of eight `perf_counter_ns` trial durations per method
divided by `iterations` for time per scan. Compare methods by the ratio
of those medians within one case. Report losses as well as gains. Avoid
extrapolating from these synthetic byte patterns to complete applications.

## Reproduce and verify

From this directory use Python 3.10+ and a C11 compiler named `cc` on
macOS or Linux. If needed on macOS, first run
`export SDKROOT="$(xcrun --show-sdk-path)"`.

```sh
work="$(mktemp -d)"
python3 -B study.py --quick --out "$work/smoke.json"
python3 -B study.py --out "$work/full.json"
python3 -I -B -S study.py --verify "$work/full.json"
```

Use new output paths. The smoke mode runs only the first two buffer
sizes, two iterations per measured trial, and a 1 MiB plus 733 byte
file. Its `mode` is `quick`. Only `--out` compiles code, with libraries
and fixtures in temporary storage.

Each `bytepair-v1` record includes environment, source and binary
digests, flags, backends, setup observations and raw cases. Each case
has `distribution`, `first`, `second`, `kind`, `size`, `block_size`,
`iterations`, `sha256`, `counts`, `warmup` and `rounds`. Each trial row
has its `order` and method-indexed `ns` and `totals` dictionaries.
`verify(data)` checks the record digest, matching text sources, design,
data digests, exact outputs and positive integer clocks without a
compiler, native code or rerunning the trials. It has no speed threshold.
Checksums alone cannot authenticate the timings or the compiler output.
