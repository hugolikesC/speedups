# Count any two byte values

`BytePair` counts two individual byte values in a buffer or file. It works
with Python 3.10+ and the standard library. Without a library it uses
Python's built-in counts. Importing the module never loads or compiles
native code.

```python
from bytepair import BytePair

counter = BytePair(ord(","), 10)
data = b"a,b\nc,d\n"
assert counter.count(data) == (2, 2)
assert counter.count(data, 4) == (1, 1)
assert BytePair(0, 0).count(b"\0x\0") == (2, 2)
```

Each target is a plain integer from 0 through 255. The two counts are
returned as a tuple, in the order supplied. Equal targets return the
same count twice. Every occurrence counts, including a delimiter inside
quotes. These are raw byte frequencies. CSV records, physical lines
without a final newline and multibyte characters require separate logic.

## Buffers and files

`count(data, length=None)` accepts plain `bytes` or `bytearray`. Omit
`length` to scan the complete buffer or pass a plain integer from zero
through its length to scan a prefix. In particular, a final short read
must exclude the unused tail of a reused buffer.

```python
buf = bytearray(65536)
commas = newlines = 0
with open("data.csv", "rb") as source:
    while n := source.readinto(buf):
        a, b = counter.count(buf, n)
        commas += a
        newlines += b
assert (commas, newlines) == counter.count_file("data.csv")
```

`count_file(path, block_size=1048576)` opens a local file in binary mode.
It requires a positive plain integer block size. Each call uses its own
reusable bytearray and sums block counts in Python integers. The counter
keeps no input or output buffer between calls. Independent callers can
share a configured counter. Keep the data stable during each call,
including from other threads. A native call can release the interpreter
lock. The wrapper pins writable storage while C reads it.

## Optional native build

Use a trusted library compiled from [pair.c](pair.c) for the architecture
of the calling Python interpreter. For macOS with command line tools,
run these commands here.

```sh
export SDKROOT="$(xcrun --show-sdk-path)"
build="$(mktemp -d)"
lib="$build/pair.dylib"
cc -O3 -std=c11 -fPIC -dynamiclib pair.c -o "$lib"
```

On Linux use the following commands.

```sh
build="$(mktemp -d)"
lib="$build/pair.so"
cc -O3 -std=c11 -fPIC -shared pair.c -o "$lib"
```

Then pass the explicit path to the constructor.

```sh
python3 -B - "$lib" <<'PY'
import sys
from bytepair import BytePair

pair = BytePair(0, 255, library=sys.argv[1])
print(pair.backend, pair.count(bytes(range(256)) * 128))  # (128, 128)
PY
```

`backend` reports `builtin`, `portable` or `neon`. An explicitly requested
library must load successfully. Reuse the counter across calls to avoid
repeated setup. Prefixes shorter than 2,048 bytes use two built-in counts
even with a native library. This fixed cutoff limits call overhead and
does not predict the crossover on every system.

The C function `scan_pair(src, n, first, second, out)` takes a pointer
to `n` readable bytes, a `size_t` length, two `uint8_t` targets and a
pointer to two writable, aligned `uint64_t` counters. Input alignment
is unrestricted. A null source is valid only for zero length. Targets
are supplied on every call, so the same build works for every pair.

The code uses four 16-byte NEON vectors on supported AArch64 builds.
Define `SCAN_PORTABLE` to use the standard C11 loops, which a compiler
may also vectorize. Both versions accumulate 64 independent byte lanes
per target for at most 255 iterations before widening. A lane can
therefore reach 255 but cannot wrap, even on repeated matching bytes.
A bounded loop handles the final 0 to 63 bytes.

## Check locally

```sh
python3 -B check.py
python3 -B check.py --library "$lib"
python3 -B check.py --build
python3 -B check.py --build --sanitize
```

The first command checks the built-in path alone. The second also checks
an existing library. The last two compile default and forced-portable
variants in temporary directories. Checks cover exact types, prefix and
file boundaries, the native cutoff, buffer pinning and concurrent callers.
The optional native AddressSanitizer and UndefinedBehaviorSanitizer checks
exercise all 65,536 ordered pairs plus misaligned and dense inputs. They
require a compiler with the corresponding sanitizer runtimes.
