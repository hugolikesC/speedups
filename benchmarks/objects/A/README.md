# Stateless UTF-8 object writer

`_fastobjects.make()` creates an independent writer. Pass `writer.encode(record)`
a plain `dict` with plain `str` keys and values drawn from plain `str`, signed
64-bit `int`, `True`, `False` and `None`. It returns compact UTF-8 JSON as
immutable `bytes` in insertion order. Keys, order and values can all change
between calls. `writer.clear()` returns `None` and the writer stays usable.

Unsupported types, including subclasses, raise `TypeError`. Out-of-range
integers and surrogate code points raise `ValueError` or a subclass. The
writer checks exact types before conversion. A failed call leaves no state.

## How it works

One `PyDict_Next` pass reads each pair without a second lookup. Compact ASCII
uses CPython's one-byte accessor. For compact non-ASCII strings up to 16 code
points, the writer checks and encodes scalars straight into the output buffer.
This saves a UTF-8 allocation on fresh labels. Repeated non-ASCII strings
can be faster with a cached UTF-8 view. For longer strings and legacy storage,
the writer uses CPython's strict UTF-8 conversion.

Only ASCII controls, quotes and backslashes need escaping. A portable
eight-byte test skips plain UTF-8 runs. Two overlapping four-byte windows
cover tails of four to seven bytes. Escapes use bounded chunks before the
word scan resumes. Integers use a table of decimal digit pairs.

Each call starts with 2 KiB of stack space, grows checked temporary storage
as needed, copies the result into Python bytes and releases the scratch
space. Time scales with dictionary traversal and output length. Temporary
space scales with output length. CPython may cache a UTF-8 view on a string.
The writer retains no inputs or replies. It always processes the entire
record, even when two consecutive inputs are identical.

## Build and check

Use GIL-enabled CPython 3.10 or later, matching development headers, a C11
compiler and the main interpreter on macOS or Linux. Keep the record stable
during each call and use a writer from one thread at a time. Run in this
directory.

```sh
python3 -B - <<'PY'
import shlex, subprocess, sys, sysconfig
cc = shlex.split(sysconfig.get_config_var("CC") or "cc")
opts = ["-O3", "-DNDEBUG", "-std=c11", "-fPIC", "-Wall", "-Wextra"]
opts += ["-I" + sysconfig.get_path(k) for k in ("include", "platinclude")]
link = ["-shared"]
if sys.platform == "darwin":
    sdk = subprocess.check_output(
        ["xcrun", "--sdk", "macosx", "--show-sdk-path"], text=True
    ).strip()
    link = ["-isysroot", sdk, "-bundle", "-undefined", "dynamic_lookup"]
out = "_fastobjects" + sysconfig.get_config_var("EXT_SUFFIX")
subprocess.run(cc + opts + link + ["objects.c", "-o", out], check=True)
subprocess.run([sys.executable, "-B", "check.py", out], check=True)
PY
```

For an existing build, run `python3 -B check.py path/to/_fastobjects.so`
with its matching interpreter. A fresh process compares exact bytes with
`json.dumps` using `ensure_ascii=False`, `allow_nan=False` and compact
separators. It covers all Unicode scalars, digit boundaries, buffer growth,
reordering, retained replies, hostile types and recovery after errors.
