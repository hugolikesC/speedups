# Build and load the optional native row writer

Use this writer when each reply has the same labels and contains only
strings, integers or nulls. It returns a complete, sorted JSON document
after every update. Importing `speedups.fastrows` does not build or
search for a binary. The Python `speedups.FixedRows` API remains
available without a compiler.

## Try it

Use regular GIL-enabled CPython 3.10+ on macOS or Linux. Building requires
a local C11 compiler, matching Python development headers and a directory
on a filesystem with hard links. Choose a new or empty directory.

```python
from speedups.fastrows import build, load

binary = build("rows-build")
make = load(binary)
send = make(("west", "east"))
first = send.encode((17, None))
assert first == b'[["east",null],["west",17]]\n'
assert send.encode((17, "ready")) == b'[["east","ready"],["west",17]]\n'
send.clear()
print(first.decode('ascii'), end='')
```

For a separate build step, the command below prints just the absolute
extension path on standard output. The second process uses that file
without a compiler, headers or access to the C source.

```sh
directory=$(mktemp -d)
binary=$(python3 -m speedups.fastrows "$directory")
python3 - "$binary" <<'PY'
import sys
from speedups.fastrows import load

make = load(sys.argv[1])
sys.stdout.buffer.write(make(("west", "east")).encode((17, "ready")))
PY
```

**Load only files you trust.** Loading a native extension runs its code.
The filename check enforces the current interpreter's extension suffix.
It cannot establish the origin or safety of the binary.

## Build and loading rules

- `build(directory)` returns a `pathlib.Path`. It reads the bundled
  [C source](../speedups/rows.c) with `importlib.resources`, including
  when the package is read from a ZIP file. It compiles in a temporary
  subdirectory and links the finished binary into place without
  overwriting an existing file. Nothing is downloaded or installed.
- The compiler comes from `CC` or the running interpreter's configuration.
  On macOS the build uses `SDKROOT` or asks the installed `xcrun` for
  the local SDK. Use a trusted toolchain targeting the current interpreter.
- `load(path)` takes the specific file, including the full platform suffix
  after `_fastrows`. It returns the `make` function. There is no directory
  scan, change to `sys.path`, implicit compilation or fallback. Use a new
  directory and fresh Python process when changing binaries. Rebuild for a
  different Python minor version, platform or architecture.
- This targets the main interpreter on ordinary GIL-enabled CPython.
  Windows and free-threaded builds are unsupported. The local package
  checks ran on macOS arm64 with CPython 3.10.22, 3.13.18 and 3.15.3.
  The Linux build path has not been tested here.

## Row contract

`make(names)` accepts an exact tuple of distinct plain strings. Pass
`encode(values)` an exact tuple in that same input order. Each scalar
must be a plain string, `None` or a plain integer from −10¹⁸ to 10¹⁸
inclusive. Booleans and subclasses are rejected. Use positional arguments
and one caller per instance. This native interface has one checked path.

Wrong types raise `TypeError`. Duplicate labels, a wrong width and an
out-of-range integer raise `ValueError`. A failed edit leaves the writer
usable. `clear()` forgets its previous tuple and reply while preserving
the label layout and scratch space. Earlier returned bytes stay valid.

Labels are sorted in Python string order before escaping. The result
is compact ASCII JSON containing `[label, value]` pairs with a final LF.
The writer can reuse an identical reply. For changes it checks the new
values, formats replacements and copies unchanged runs into a fresh
buffer. An update may still scan all rows and write every output byte.
Allow memory for a saved tuple and reply, the layout, per-row scratch
space and the replacement being built.

## Check a checkout

The first command needs no compiler. The second also performs opt-in
temporary builds, including a ZIP-based command-line build and a
separate load without the C source.

```sh
python3 -B -m unittest discover -s tests -p test_fastrows.py
SPEEDUPS_BUILD_FASTROWS=1 python3 -B -m unittest discover -s tests -p test_fastrows.py
```

## Version 0.16

The [combined implementation](../benchmarks/pipeline/accelerated/next/combined/README.md)
checks where printable ASCII text can go straight into an answer. Strings
requiring escapes or Unicode conversion still use the standard JSON encoder.
It stages integers, checks the widths of all changes and emits digits directly.
When each changed field is an integer occupying its old byte width, it can
copy the whole previous reply once and overwrite those positions. The code
assumes trusted standard-library implementations. Replacing encoder globals
or patching function bodies in place is outside the contract.

A prebuilt library remains the version you compiled. Build in a fresh
directory after upgrading the package, then pass the new path to `load`.

## What was timed

The [new test](../benchmarks/pipeline/accelerated/next/RESULTS.md) uses the same
C source with the experiment's compiler wrapper. It measures full replies
with the binary already loaded. On 44 fresh streams the 0.16 writer was
faster than 0.15 on every stream in both Python versions. It beat the
fastest direct choice on 30 of 44. Test your own documents and account
for how often you pay for setup.

The [first experiment](../benchmarks/pipeline/accelerated/RESULTS.md) and
[original startup test](../benchmarks/pipeline/accelerated/startup/RESULTS.md)
used the [0.15 source](../benchmarks/pipeline/accelerated/native/rows.c).
The [six-way process comparison](../benchmarks/pipeline/accelerated/startup/PACKAGE.md)
also timed that earlier library through the explicit helper from a fresh
process. It won 11 of 12 rounds against the better direct method for 32
passes on each interpreter and one of 12 for a single pass. The helper
and direct import used the same prebuilt binary.

A [new comparison in full programs](../benchmarks/pipeline/accelerated/next/transfer/RESULTS.md)
holds the calculator fixed. Replacing 0.15 with 0.16 cut the sum of
medians by about 2% on CPython 3.13 and 2.5% on 3.15 in 22 applications.
The change is larger when measuring just the output step in eight
prepared project views. Those exports fell from 0.186 to 0.106 ms and
from 0.179 to 0.105 ms respectively.

For frequent short jobs see the [prebuilt loader](prebuilt.md). Its
[fresh-process comparison](../benchmarks/requests/native/startup/load/RESULTS.md)
separates the cost of reading a new library file from that of the Python
imports needed to load it.
