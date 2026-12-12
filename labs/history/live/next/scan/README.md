# Count LF and TAB in one pass

`scan.c` is an optional C11 routine for the byte values 10 and 9. It works
on binary data including NULs and unaligned input. The Python wrapper uses
only `ctypes` and the standard library. Importing `scanner.py` neither builds
nor loads a library. Pass the explicit path to your own trusted build when
constructing a scanner.

## Local build

From this directory, create temporary storage for the library.

```sh
build="$(mktemp -d)"
```

On macOS with the command line tools installed, run the following.

```sh
export SDKROOT="$(xcrun --show-sdk-path)"
lib="$build/scan.dylib"
cc -O3 -std=c11 -fPIC -dynamiclib scan.c -o "$lib"
```

On Linux with a C11 compiler, use these commands.

```sh
lib="$build/scan.so"
cc -O3 -std=c11 -fPIC -shared scan.c -o "$lib"
```

Use `-DSCAN_PORTABLE` to disable explicit AArch64 NEON intrinsics.
A compiler may still vectorize the standard C loops. The backend is
selected at compile time. Build for the architecture of your interpreter.

## Python 3.10+

```sh
python3 -B - "$lib" <<'PY'
import sys
from scanner import Scanner

counter = Scanner(sys.argv[1])
data = bytearray(b"one\ntwo\tthree\n")
print(counter.backend, counter.count(data, len(data)))  # (2, 1)
print(counter.count_file("scan.c"))
PY
```

`counter.count(buffer, length)` returns `(lf, tabs)` over the first
`length` bytes. Supply a plain `bytes`, a plain `bytearray` or a writable,
one-dimensional contiguous byte memoryview. The length must be a plain
integer within bounds. Pass the number of bytes actually filled, especially
on a final short read. The wrapper passes a pointer into the input without
slicing the payload. It pins writable storage during the call. Keep the
contents stable throughout the scan, including from other threads.
`ctypes.CDLL` can release the interpreter lock.

`counter.count_file(path, block_size=1048576)` reads a local file in binary
mode and adds the chunk counts in Python integers. LF counts are additive.
To count physical lines, add one **once** for a nonempty file whose last
byte is not LF. No newline conversion or text decoding takes place.

## C interface and bounds

```c
void scan_lf_tab(const uint8_t *src, size_t n, uint64_t out[2]);
int scan_uses_neon(void);
```

Supply exactly `n` readable bytes and two writable, properly aligned
64-bit counters. Input alignment is unrestricted. A null input pointer
is valid only for zero length. The function overwrites both counters
in LF, TAB order. The second function reports whether explicit NEON
was compiled in.

Each step consumes 64 bytes in four 16-byte vectors. A NEON equality
comparison yields either zero or an all-ones byte. Subtracting the
comparison increments the matching lane modulo 256. After at most
255 steps the code widens and sums the lanes, so even a block consisting
only of LF bytes cannot overflow a lane. Each reduction contributes at
most 16,320 to a 64-bit total. The standard C implementation keeps the
same 64 independent byte counters for each value. Both variants finish
the last 0 to 63 bytes with a bounded loop. No trailing padding is needed.

## Verification and limits

```sh
python3 -B check.py --library "$lib"
python3 -B check.py --build
python3 -B check.py --build --sanitize
```

The first command checks your existing library. The other two explicitly
compile default and forced-portable variants in temporary storage. The
last also runs standalone native checks with AddressSanitizer and
UndefinedBehaviorSanitizer where available. Tests compare against Python
byte counts on dense matches, random data, offsets, tails, refill lengths
and sizes around the lane reduction boundary.

Loading a native library executes code. Use matching sources and a trusted
local path. Build cost, Python call overhead and file I/O all matter.
Small inputs can be quicker with two built-in counts. Reading, validation
and other processing still contribute to total application time.

## Reproduce the comparisons

The [results](RESULTS.md) cover buffers, primed local files and complete Git
sessions, including startup. Run the following from this directory to
validate the ten saved recordings without compiling a library.

~~~sh
python3 -I -B -S tables.py --check
python3 -I -B -S tables.py
~~~

For fresh measurements see the [two built-in counts](test/README.md),
[simple C loops](controls/README.md), [eager loading](engine/PLAN.md),
[deferred loading](lazy/PLAN.md) and [arbitrary pairs](pair/PLAN.md).
The [BytePair wrapper](pair/README.md) also supports equal targets.
