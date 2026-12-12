# Direct C controls for LF and TAB counts

[direct.c](direct.c) uses one loop by default. Each byte contributes
either zero or one to each of two 64-bit counters. Define `TWO_PASSES`
to use two independent loops, one per counter. Both variants expose the
same interface as [scan.c](../scan.c) and use the same Python wrapper.

These controls leave instruction selection, unrolling and vectorization
to the compiler. There are no data-dependent branches in the source.
The compiler may generate vector instructions or fuse loops. The names
refer to the source implementation. Both return zero from
`scan_uses_neon()`, which indicates the absence of explicit intrinsics.

## Build both libraries

From here, on macOS with the command line tools installed, run the
following commands.

```sh
export SDKROOT="$(xcrun --show-sdk-path)"
build="$(mktemp -d)"
cc -O3 -std=c11 -fPIC -dynamiclib direct.c -o "$build/one.dylib"
cc -O3 -std=c11 -fPIC -dynamiclib -DTWO_PASSES direct.c -o "$build/two.dylib"
```

On Linux use `-shared` in place of `-dynamiclib` and use `.so` for both
file extensions. Load each trusted library by passing its path to
[Scanner](../scanner.py). Both report `backend == "portable"`, so retain
the build flags when identifying the variants.

The C function `scan_lf_tab(src, n, out)` accepts a pointer to `n`
readable bytes and overwrites two aligned `uint64_t` counters in LF,
TAB order. Any input alignment is valid. A null input is allowed only
for zero length. Each counter grows at most to the input length.
`Scanner.count(buffer, length)` checks bounds and returns the two counts.

## Checks

```sh
python3 -B check.py --build
python3 -B check.py --build --sanitize
```

The first command builds both variants in temporary storage and runs
the [shared synthetic checks](../check.py) using Python 3.10+. They cover
unaligned offsets, short tails, dense matches, partial buffers and files.
The optional second command also builds standalone native executables
for AddressSanitizer and UndefinedBehaviorSanitizer with a supporting
compiler. These are correctness checks and have no performance threshold.
