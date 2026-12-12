# Bounded scratch and direct copies for long JSON strings

This supplementary control starts from [writer A](../A/objects.c).
`_fastobjects.make()` returns a writer with `encode(record)` and `clear()`.
Each call checks and emits the entire dictionary. Keys, order, record
width and scalar types can all change. No layout, input object or prior
answer is cached.

Use an exact dictionary with plain string keys. Values must be plain
strings, signed 64-bit integers, booleans or `None`. Surrogates are
invalid. The result is compact UTF-8 JSON in insertion order, without
a newline. Unsupported types raise `TypeError`. Invalid scalar values
raise `ValueError` or a subclass. Use one caller per writer and keep
the record stable throughout each call.

## Storage strategy

A writes a contiguous temporary document, then copies it into Python
bytes. This variant keeps A's escaping predicate, scalar checks and
number formatting. For a string of at least 256 UTF-8 bytes, the writer
looks for a clean prefix in eight-byte units. If that prefix reaches
256 bytes, store its input pointer, length and insertion offset in a
call-local array. Put the opening quote, escaped remainder and closing
quote into the compact buffer. After 64 deferred runs the writer uses A's
ordinary copy path for further strings.

Insertion offsets are ordered and relative to the start of the buffer.
They survive relocation. The input dictionary owns the unmodified
strings for the entire call. A split within a UTF-8 character is safe
because continuation bytes cannot need JSON escaping. The final size is
the compact length plus every deferred length, checked before addition.
One exact allocation receives alternating compact pieces and borrowed
prefixes. For example, encoding `{"data": "z" * 1_000_003}` copies
1,000,000 bytes directly from the string and only 14 bytes from scratch.

## Memory and limits

- Each call has a 2 KiB local buffer and 64 descriptors, typically
  another 1,536 bytes on a 64-bit host. When a heap buffer is available
  the writer reuses it. Heap growth is geometric with checked sizes.
- At rest a writer owns at most 65,536 bytes of raw scratch. A larger
  allocation, a rejected record, `clear()` or destruction frees the heap
  storage. Scratch may contain old output bytes. Releasing it does not
  guarantee erasure. `writer.__sizeof__()` includes retained capacity
  but excludes allocator overhead and temporary allocations.
- A large, heavily escaped document can still require scratch proportional
  to output size while its reply is being allocated. CPython can cache a
  UTF-8 representation on the input string. The writer never owns that
  cache. Short records can pay extra branching costs. No throughput claim
  follows from reducing the number of copies.

## Build and check

Use regular GIL-enabled CPython 3.10+ on macOS or Linux with matching
development headers and a C11 compiler. From this directory run

```sh
python3 -I -B -S - <<'PY'
from pathlib import Path
import shlex, subprocess, sys, sysconfig, tempfile
cc = shlex.split(sysconfig.get_config_var("CC") or "cc")
flags = ["-O3", "-DNDEBUG", "-std=c11", "-fPIC", "-Wall", "-Wextra"]
flags += ["-I" + sysconfig.get_path(k) for k in ("include", "platinclude")]
if sys.platform == "darwin":
    sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
    flags += ["-isysroot", sdk, "-bundle", "-undefined", "dynamic_lookup"]
else:
    flags += ["-shared"]
with tempfile.TemporaryDirectory() as d:
    path = Path(d) / ("_fastobjects" + sysconfig.get_config_var("EXT_SUFFIX"))
    subprocess.run([*cc, *flags, "objects.c", "-o", path], check=True)
    subprocess.run([sys.executable, "-I", "-B", "-S", "-bb", "-X", "dev",
                    "check.py", path], check=True)
PY
```

For an existing trusted binary, run `python3 -I -B -S -bb check.py PATH`.
The test compares complete replies with `json.dumps`, stresses split UTF-8
characters, overflow into scratch, the run limit, invalid inputs and old
outputs, and checks reference counts and the capacity limit.
