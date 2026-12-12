# Reusing fields in changing JSON objects

`_fastobjects.make()` creates an independent writer. Call
`writer.encode(record)` for compact UTF-8 bytes in insertion order. The
dictionary may change between calls. Each result is an immutable snapshot.
`writer.clear()` releases the snapshot, field references and scratch arrays.

Use an exact `dict` with plain `str` keys. Values may be plain strings, signed
64-bit integers, booleans or `None`. Surrogates and out-of-range integers raise
`ValueError` or a subclass. Unsupported types raise `TypeError`. Use one call
at a time in the main interpreter and leave the input unchanged during a call.

## How reuse works

The writer walks the current dictionary and checks the previous entries in
order. An equal prefix needs one copy. An entirely equal record can return
the previous bytes. Equality always requires the same exact scalar type,
so changing `1` to `True` changes the result.

A misplaced key prompts a lookup in a lazily built index over the last
snapshot. A hash narrows the search to at most eight probes. Full key equality
decides a hit. A miss uses ordinary UTF-8 validation and quoting. A hit copies
the quoted name, or the whole pair when its value is equal. Consecutive
unchanged positions share a copy. Equal widths and a hit for every distinct
key prove a permutation, so the writer can update the existing index after
the move. Membership changes invalidate it.

The writer measures and validates the entire edit before allocating the
answer. It keeps the old bytes alive through the last copy. It retains one
reply and up to two immutable scalar references per active field. Equal
prefixes may keep earlier equal objects. It never owns the caller's dict.

For a maximum attempted width of **N** since the last clear, field storage
uses at most 1.25 N cells and the index uses at most 4 N words. Together
they request at most **202 N bytes** on supported builds, excluding allocator
overhead and temporary space during reallocation. This bound covers the C
arrays only. Allow separately for the writer, live scalars, UTF-8 buffers
that CPython may cache on strings and both replies during a change. Heavy
schema churn and hash collisions can reduce reuse. All records still need
an ordered scan.

## Build and check

Use a C11 compiler and GIL-enabled CPython 3.10+ with development headers on
macOS or Linux. Run from this directory.

```sh
python3 -B - <<'PY'
import subprocess, sys, sysconfig, tempfile
from pathlib import Path
link = ["-bundle", "-undefined", "dynamic_lookup"] if sys.platform == "darwin" else ["-shared"]
headers = {sysconfig.get_path(p) for p in ("include", "platinclude")}
with tempfile.TemporaryDirectory(dir=".") as folder:
    lib = Path(folder) / ("_fastobjects" + sysconfig.get_config_var("EXT_SUFFIX"))
    subprocess.run(["cc", "-O3", "-std=c11", "-fPIC", *("-I" + h for h in headers),
                    "objects.c", *link, "-o", str(lib)], check=True)
    subprocess.run([sys.executable, "-B", "check.py", str(lib)], check=True)
PY
```

For an existing build use `python3 -B check.py PATH_TO_EXTENSION`.
The checks launch a fresh interpreter and compare bytes against standard
library JSON, including reordered fields, forced lookup collisions,
control characters, integer limits, rejection recovery and reference release.
