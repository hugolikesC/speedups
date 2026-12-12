# Strict fixed-row JSON audit

This offline check uses the [FixedRows contract](../../../../docs/fixed.md)
and standard-library Python 3.10+. It calls `make(names)`, then only
`encode(values)` and `clear()`. It never uses `encode_trusted`.

From the repository root, check the package reference as follows.

```sh
audit=benchmarks/pipeline/accelerated/audit/check.py
python3 -I -B -S -bb "$audit" --reference
```

For a separate implementation, set `module` to the explicit local path of
a trusted `candidate.py` or a compatible built extension such as
`_fastrows.cpython-313-darwin.so`. The module must export `make`.
Use a fresh process and the matching interpreter for each module. Loading
the file executes its code. The checker does no compiling or downloading.

```sh
python3 -I -B -S -bb "$audit" --module-file "$module"
```

Alternatively, import `exercise` from `check.py` and pass a factory directly.
It returns a small summary or raises on a mismatch.

## Coverage

Each valid reply is compared as exact bytes with sorted name/value pairs
encoded by `json.dumps` in compact ASCII mode, including the final LF.
The checks cover the entire Unicode code point range in 4,096-character
blocks, ASCII controls, embedded NULs, lone surrogates and long runs
around block boundaries. A single astral character and its two separate
surrogate characters can escape identically. They remain distinct Python
labels, ordered before escaping.

The suite swaps −1 and −2, which collide under CPython hashing, and tests
integer boundaries through a 65,537-bit magnitude. It rejects booleans,
floats, subclasses, wrong widths and duplicate names. It forces fresh
joins after rejected updates at different positions, replaces the contents
of source lists, repeats clears and checks old replies after destruction.

On ordinary GIL-enabled CPython builds an additional check compares
reference counts of freshly allocated objects before use, after clearing
and after destruction. It also compares old replies with independent
copies. This detects extra retained references to those sampled objects.
It cannot measure native allocation leaks, copied fragments or peak memory.
Portable reply and exception checks still run when the reference-count
probe is skipped.

The package reference passed 813 reply checks and 133 expected exceptions
per run with the reference-count probe enabled on CPython 3.10.22, 3.13.18
and 3.15.3. The suite uses synthetic data and collects no timing results.
