# Count two byte values in buffers and files

Use `BytePair` to count individual byte values such as commas and LF
characters in a data export, or black and white samples in a grayscale
raster. It works with Python 3.10+ and the standard library. The default
path needs no compiler or shared library.

~~~python
from speedups.bytepair import BytePair

counter = BytePair(ord(","), 10)
data = b"one,two\nthree,four\n"
assert counter.count(data) == (2, 2)
assert counter.count(data, 8) == (1, 1)
assert counter.backend == "builtin"
assert BytePair(0, 0).count(b"\0x\0") == (2, 2)
~~~

## What counts

Supply two plain integers in the range 0 through 255. Results are a
tuple of integers in the same order. Equal targets return the same
answer twice. The built-in path counts an equal pair in a single pass.

`count(data, length=None)` accepts plain `bytes` and `bytearray` objects.
Omit the length to scan everything. To scan a prefix without slicing,
supply a plain integer between zero and `len(data)`, inclusive. Booleans
and subclasses are rejected. Wrong types raise `TypeError`. Out-of-range
values raise `ValueError`.

Every matching byte counts. A comma inside quotes contributes one, so
the result alone cannot tell you how many CSV fields a record has.
Counting LF bytes excludes an unterminated final line. Encoded text can
use multiple bytes per character.

## Files and reusable buffers

`count_file(path, block_size=1048576)` reads a local file in binary mode.
Each call uses one private reusable block. The block size must be a
positive plain integer. The totals use Python integers. File errors
propagate. For a ZIP file the method counts the bytes of the archive
itself. To count decompressed data, feed blocks from a decompression
stream to `count`.

~~~python
commas, newlines = counter.count_file("events.csv")
~~~

When the caller already owns the read loop, pass the filled length on
every call. The final read may leave data from a previous block in the
unused tail.

~~~python
buf = bytearray(65536)
totals = [0, 0]
with open("events.csv", "rb") as stream:
    while n := stream.readinto(buf):
        a, b = counter.count(buf, n)
        totals[0] += a
        totals[1] += b
assert tuple(totals) == (commas, newlines)
~~~

Independent callers can share a configured counter. **Keep every input
stable until its call returns.** A native call through `ctypes` can
release the interpreter lock. The wrapper holds a buffer export to
prevent resizing during the scan and rechecks the prefix bound after
acquiring it. Other threads can still write through the bytearray or
an alias. Such concurrent writes are unsafe during a native scan, and
neither path guarantees a consistent snapshot of changing data. Use a
lock covering all access or pass an immutable snapshot.

## Optional local C11 build

The package includes [pair.c](../speedups/pair.c). The module never
searches for, compiles or loads this helper automatically. To opt in,
build a library for your Python interpreter's architecture and pass its
trusted path explicitly. A shared library runs native code inside your
process. Use the source shipped with your package version. An explicit
load failure propagates to the caller.

Run the commands below in one shell with the Python environment that
contains the installed package. First copy the packaged source to a
fresh local directory. This also works with a package stored in a ZIP.

~~~sh
build="$(mktemp -d)"
python3 -B - "$build/pair.c" <<'PY'
from importlib.resources import files
from pathlib import Path
import sys

source = files("speedups").joinpath("pair.c")
Path(sys.argv[1]).write_bytes(source.read_bytes())
PY
~~~

On macOS with the command line tools, use the following commands.

~~~sh
export SDKROOT="$(xcrun --show-sdk-path)"
arch="$(python3 -c 'import platform; print(platform.machine())')"
lib="$build/pair.dylib"
cc -O3 -std=c11 -fPIC -arch "$arch" -dynamiclib "$build/pair.c" -o "$lib"
~~~

On Linux with a C11 compiler, use these commands.

~~~sh
lib="$build/pair.so"
cc -O3 -std=c11 -fPIC -shared "$build/pair.c" -o "$lib"
~~~

To request standard C loops, include `-DSCAN_PORTABLE` in either compiler
command. Compilers can vectorize the standard C implementation. By
default, compatible AArch64 builds use explicit NEON instructions.

Check the library on a buffer large enough to select the native path.

~~~sh
python3 -B - "$lib" <<'PY'
from speedups.bytepair import BytePair
import sys

counter = BytePair(44, 10, library=sys.argv[1])
buf = bytearray(b"\0\xff,\n" * 4096)
assert counter.count(buf) == (4096, 4096)
assert counter.count(buf, len(buf) - 1) == (4096, 4095)
print(counter.backend)
PY
~~~

The expected backend is `neon` or `portable`. The temporary build is
for this check. For later sessions keep the library in a trusted
location and pass its path to the constructor. Reuse the resulting
object. From a source checkout, run the full counter tests with
`python3 -B tests/test_bytepairs.py --library "$lib"`. Omit the library
argument for the standard tests.

## Choosing a path

The configured backend applies to prefixes of **at least 2,048 bytes**.
Smaller prefixes, including a short final block, always use built-ins.
The cutoff is a fixed dispatch rule. The actual crossover depends on
the CPU, interpreter, data and setup costs.

In the [archived pair comparison](../labs/history/live/next/scan/RESULTS.md#other-target-bytes)
on one arm64 Mac, direct built-in calls had lower medians at 512 bytes.
The default native configuration had lower medians at 64 KiB, 1 MiB and
on repeated reads of the primed files under CPython 3.13 and 3.15.
The experiment used the same C source and an earlier Python wrapper.
That wrapper counted equal targets twice on the built-in path and
handled writable buffers differently. Its ratios exclude compilation
and constructor costs. They do not measure this package version or
locate a universal crossover. Include those costs and actual file I/O
when evaluating your own workload.

## Measured package costs

The [package comparison](../labs/history/live/next/scan/pair/package/RESULTS.md)
checks the released wrapper on a generated settings file. Count LF and
equals signs in a previously read file of 4,195,683 bytes. With 64 KiB
blocks and an existing counter, the median time from open to close fell
from 6.402 to 0.339 ms on CPython 3.13.18 and from 3.165 to 0.368 ms on
3.15.3. The direct comparison uses the same block size and two built-in
counts. The file was local to an arm64 Mac.

Direct counts also beat the packaged counter for every 512-byte buffer
in the trial. Counting the same target twice is one built-in operation
in the package. On 3.15 it sometimes still beat the native method near
the cutoff. The [plan](../labs/history/live/next/scan/pair/package/PLAN.md)
describes the startup costs excluded from those measurements.
