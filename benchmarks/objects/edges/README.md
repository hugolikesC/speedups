# Compact UTF-8 object checks

From the repository root, use the same CPython interpreter to build and
load the extension. Choose a new or empty output directory. The build
requires a C11 compiler, matching Python headers and regular GIL-enabled
CPython 3.10+ on macOS or Linux.

```sh
library="$(python3 -B benchmarks/objects/build.py A fastobjects-build)"
python3 -I -B -S -bb benchmarks/objects/edges/check.py "$library"
```

Load only a trusted extension. The check takes a single file path, runs
independently of the benchmark programs and collects no timings.

For each valid record the writer goes first. The comparison then uses
`json.dumps(row, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")`
and requires exact bytes in insertion order. It also checks that the
writer leaves the input alone and saved replies survive changes to the
same dictionary, calls to `clear()` and destruction of both writers.

The suite covers all 1,112,064 Unicode scalar values in long strings and
again in fields of 16 characters. Other checks vary escape positions in
keys and values, decimal carries, signed 64-bit endpoints, and output
sizes around the 2,048-byte local buffer and several larger capacities.
Invalid types, out-of-range integers and surrogate code points must raise
the specified error class. Each rejection is followed by a valid call.

Method A passed 1,436 records, 46 rejections with recovery and 643 retained
reply comparisons on macOS arm64 with CPython 3.10.22, 3.13.18 and 3.15.3.
This finite check cannot cover every combination or every platform.

## Memory when reusing strings

Method A keeps no record between calls. For longer non-ASCII text it asks
CPython for a UTF-8 view. CPython can cache that copy on the original
string while the caller keeps it alive. For example, on the three tested
interpreters, `sys.getsizeof(text)` for `text = chr(937) * 8192` increased
by 16,385 bytes after encoding `{"text": text}` and stayed there after
`clear()`. The reference encoding of a fresh equal string left its size
unchanged. The check reports correctness independently of this implementation detail.
