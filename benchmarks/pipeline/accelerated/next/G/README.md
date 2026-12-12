# Recovery checks for the fixed-row JSON writer

A failed update can leave a cached reply looking correct while damaging the
lengths used to assemble the next reply. This audit follows a failed write
with a **different, one-field edit**. Repeating the old tuple first could
take a cache shortcut and hide the damage.

## Run one extension

Choose a trusted `_fastrows` binary built for GIL-enabled CPython 3.10 through
3.15. Use the matching interpreter for `python` in these examples. Run each
binary in a fresh process.

```sh
python -I -B -S check.py PATH_TO_BUILT_EXTENSION
```

The script loads that file directly as `_fastrows`. It does not add the
extension directory to the import path, build anything or install packages.
Isolation flags do not sandbox native code.

For the public reference, set `NATIVE` to the directory containing `rows.c`
and `build.py`. From the directory containing this audit, a separate
temporary build on macOS or Linux can be checked with these commands.

```sh
build=$(mktemp -d)
ext=$(python -I -B -S "$NATIVE/build.py" "$build")
python -I -B -S check.py "$ext"
```

The reference prints the following summary and exits successfully.

```json
{"expected_errors": 160, "held_replies": 159}
```

A mismatch raises an exception with the current test case. Byte differences
include the first differing offset and short excerpts.

## What the probes exercise

* The writer receives a tuple of unique plain string labels. Its value
  tuples contain only plain strings, `None` and plain integers from −10¹⁸
  through 10¹⁸. Every successful snapshot is compared with compact ASCII
  JSON followed by LF. The oracle sorts raw labels before escaping. A
  surrogate pair and a single supplementary character can have identical
  escapes while occupying distinct rows.
* The audit temporarily replaces `json.JSONEncoder.encode` during construction,
  then restores it in a `finally` block. The writer retains the bound method.
  This allows a synthetic `MemoryError`, a non-string result, a string
  subclass, non-ASCII text or an unescaped surrogate at a known position.
  The standard encoder remains available for independent expected bytes.
* In the nine-row update, two integer widths first change by +19 and −19.
  A longer escaped string and a null then move the remaining payloads.
  The fifth row fails. A second probe fails at the sixth sorted row, which
  is the ninth caller position and only the second change. Retries cover
  initial writes, populated caches, identical rejected tuples and repeated
  calls to `clear()`.
* Two writers receive the same tuple objects with opposite label orders.
  A callback tries to reuse its own writer and also calls the second writer,
  which reaches back into the first. The audit checks caught and propagated
  errors, including recursion from a weak-reference callback during cleanup.
  It also checks rejection of booleans, NaN, deceptive classes and objects
  whose equality with themselves is false. Validation must leave their
  comparison and conversion methods untouched.
* Weak references and reference-count differences check selected temporary
  objects, failed layouts, retired tuples, returned bytes and a deliberate
  cycle through the bound encoder. Saved replies are compared again after
  clearing and releasing writers.

## Scope

These are compatibility checks for the public writer. They include its
exception classes, sorted-row error precedence and reentrancy behaviour.
The injection simulates a callback failure. It cannot establish correctness
under actual allocator exhaustion or prove the absence of leaks. There is
no speed measurement.

The contract and injection technique come from the public `speedups`
sources in `benchmarks/pipeline/accelerated/native/`, specifically `rows.c`,
`build.py` and `check.py`, and the companion
`benchmarks/pipeline/accelerated/audit/check.py`.
The test data here are synthetic.
