# Checked JSON string escaping

This drop-in `rows.c` changes only `quoted()` from
`benchmarks/pipeline/accelerated/native/rows.c` in the speedups project.
It builds the same `_fastrows` extension for ordinary GIL-enabled CPython.
The public C interface used here is specific to CPython. Build separately
for each interpreter.

`make(names)` takes a plain tuple of distinct plain strings. Pass an equal-width
plain tuple to `writer.encode(values)`. Scalars must be exact built-in strings,
integers of magnitude at most 10¹⁸, or `None`. Booleans and subclasses are
rejected. The result is compact ASCII JSON in Python label order followed by
one LF. Calling `writer.clear()` drops the previous snapshot and keeps the layout.

## What changes

The writer still captures `json.JSONEncoder().encode` once at construction.
For a bound method, the new path passes its original receiver and the string
directly to the captured function with `PyObject_Vectorcall`. The method owns
both borrowed references throughout the call. Other callables keep the
original single-argument dispatch.

Calling the captured method matters. A replacement installed during construction
must keep working after restoration. The standard method can also observe later
changes to `json.encoder.encode_basestring_ascii`. Caching that helper directly
would miss those changes.

The storage check runs **after escaping**. For an exact compact ASCII result,
its one-byte data and character count give the bytes and length directly.
This also works for strings containing controls, non-ASCII text, supplementary
characters and lone surrogates. The patch retains the result until copying or
cleanup. Other results keep the original type, UTF-8 conversion and length
checks, including the error on an unpaired surrogate returned by a custom
encoder. Label sorting, validation, reply assembly and state commits are
unchanged.

## Reproduce

Use a C11 compiler and the matching development headers on macOS or Linux.
From this directory, set `NATIVE` to the unmodified public
`benchmarks/pipeline/accelerated/native` directory. The temporary copy lets
the original builder find the replacement source next to it.

```sh
work=$(mktemp -d "$PWD/build-XXXXXX")
cp "$NATIVE/build.py" rows.c "$work/"
new=$(python3 -B "$work/build.py" "$work/new")
old=$(python3 -B "$NATIVE/build.py" "$work/old")
python3 -I -B -bb -X dev "$NATIVE/check.py" --load "$new"
python3 -I -B -bb -X dev "$NATIVE/../audit/check.py" --module-file "$new"
python3 -I -B -bb -X dev check.py "$new"
python3 -I -B -bb check.py "$new" --compare "$old"
```

The local check covers mixed string widths, interrupted updates, reentrant
calls, temporary ownership, non-method callables and garbage collection.
Supply only trusted extension files. The final command adds an optional
comparison using locally generated strings.

## Local measurements

Each number is the median of nine paired ratios of prior time to new time on
macOS arm64. Within each pair the order was randomized. Each timed call
returned a complete 48-field reply. The two input tuples were prepared before
timing. All fields alternated between different strings except in the single
change case. These are warm timings excluding construction and teardown.

| Synthetic payloads | CPython 3.13.18 | 3.14.8 | 3.15.0 |
| --- | ---: | ---: | ---: |
| Controls, quotes and backslashes | 1.069× | 1.104× | 1.085× |
| Accented Latin | 1.044× | 1.092× | 1.067× |
| Basic Multilingual Plane text | 1.025× | 1.095× | 1.055× |
| Supplementary characters and lone surrogates | 1.018× | 1.087× | 1.056× |
| One changed field | 1.020× | 1.011× | 1.001× |
| Long, escape-heavy strings | 1.000× | 0.999× | 0.997× |

The gain comes from reducing fixed work per changed string. The standard
encoder still escapes each character, and the writer still copies the complete
reply. One edit saved little. Long strings were effectively tied, with slight
slowdowns in two runs. Ratios close to one can move with system load.

Both public correctness suites and the local checks passed on the three
interpreter versions above. CPython 3.10 through 3.12 and Linux were not
tested locally. Free-threaded builds remain excluded.
