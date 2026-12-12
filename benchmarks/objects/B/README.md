# Reusing JSON fragments across ordinary dictionaries

`_fastobjects.make()` creates an independent writer. Each `encode(record)`
returns a complete compact UTF-8 JSON object as immutable `bytes`, in the
dictionary's insertion order. No schema or change list is needed.

```python
from _fastobjects import make

writer = make()
record = {"city": "東京", "active": True}
first = writer.encode(record)
record["active"] = 1
record["city"] = record.pop("city")
assert writer.encode(record) == '{"active":1,"city":"東京"}'.encode()
writer.clear()
assert first == '{"city":"東京","active":true}'.encode()
```

## How reuse works

Each position holds a checked scalar and its encoded width. Keys and values
occupy separate positions. The first key includes the opening brace, later
keys include the comma, and values include the colon. This lets a renamed
key reuse the value beside it. An insertion that shifts many entries can
require re-encoding most of the record.

The writer walks the dictionary once on every call. Unchanged positions
form byte ranges to copy from the previous reply. Changes are validated and
measured before the new bytes are allocated. The writer then copies the
ranges, emits replacements and commits the new snapshot. An unchanged
record reuses the previous bytes. Short non-ASCII strings can be encoded
directly in scratch space on CPython 3.12 and later. The general UTF-8 path
checks eight bytes at a time for escapes.

The writer holds the last reply and one immutable scalar per active
position, which may be an equal earlier object. It never holds the input
dictionary. Scratch capacity grows with the largest record. `clear()` drops
the snapshot and frees that storage. Changed replies still require full
output space. Rebuilt equal strings may require content comparisons.

## Supported inputs

Use an exact built-in `dict` with plain string keys. Values can be plain
strings, signed 64-bit integers, booleans or `None`. Strings must contain
Unicode scalar values. Subclasses, floats and nested objects raise
`TypeError`. Surrogates and out-of-range integers raise `ValueError` or a
subclass. Mutate the dictionary only between calls. Use one writer at a
time in the main interpreter, without reentrant calls.

## Build and verify

Use a C11 compiler and GIL-enabled CPython 3.10 or later on macOS or Linux.
Run in a clean copy of this directory.

```sh
python3 -B - <<'PY'
import shlex, subprocess, sys, sysconfig
cc = shlex.split(sysconfig.get_config_var("CC") or "cc")
incs = {"-I" + sysconfig.get_path(k) for k in ("include", "platinclude")}
flags = ["-O3", "-DNDEBUG", "-std=c11", "-fPIC", "-Wall", "-Wextra"]
link = ["-shared"]
if sys.platform == "darwin":
    link = ["-bundle", "-undefined", "dynamic_lookup"]
out = "_fastobjects" + sysconfig.get_config_var("EXT_SUFFIX")
subprocess.run([*cc, *flags, *incs, *link, "objects.c", "-o", out], check=True)
subprocess.run([sys.executable, "-B", "check.py", out], check=True)
PY
```

For an existing build, pass its file path to `python3 -B check.py`. The
check launches a fresh interpreter, compares full bytes against `json.dumps`
and tests rejection, recovery, object lifetimes and saved replies.

The unchanged-range and decimal formatting techniques draw on the fixed
label writer in `benchmarks/pipeline/accelerated/next/combined/rows.c`.
