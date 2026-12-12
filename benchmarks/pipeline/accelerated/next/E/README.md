# Reusing JSON string bytes across columns

This is a drop-in replacement for `benchmarks/pipeline/accelerated/native/rows.c`.
It keeps the original `_fastrows.make(names)`, `writer.encode(values)` and
`writer.clear()` API. Use GIL-enabled CPython 3.10–3.15 and the public C11 build
helper. The label sort, integer formatter, value checks and output format are
unchanged.

## How it works

When a long string moves to another column, its quoted bytes can already be
in the last immutable reply. After copying an edit, the writer records the
field and its new byte offset in an already consumed patch. It records at
most 64 changed payloads of at least 66 encoded bytes in a frame where reuse
was enabled. Only strings can reach that size. Record number `k` can only
overwrite a patch at or before the one just copied. It never overwrites the
owner or data pointer needed for cleanup.

On the first edit of the next row, the writer indexes these slices before
reusing the patch array. The previous tuple supplies the exact keys. A
changed plain string of at least 64 code points probes up to four slots in
a 64-entry table. A hit requires full Python string equality. A miss uses
the original encoder and makes the result available to later columns of
the same row. Hash collisions can cost hits. Even strings with identical
JSON spellings remain distinct keys.

The old reply and all temporary owners live through the last copy. Failed
attempts can discard the optional index, but leave the published tuple,
reply and field lengths intact. Equal rows keep the old snapshot. Clearing
or replacing it drops all prior eligibility.

## Bounds and limits

* The index retains **zero additional Python objects and zero string or
  reply bytes**. One integer tracks up to 64 field and offset pairs in
  existing scratch storage. The C build caps that metadata at 1,028 bytes
  including the counter and caps the call-local table at 2,112 bytes.
  The original row, reply and scratch still scale with the input.
* The optimization targets values repeated within a row or moved from the
  preceding edited row. It keeps no history across gaps. Unique strings,
  large working sets and sparse edits without repeats can lose time to
  hashing, probing and checking the encoder.
* The fast path assumes the ordinary deterministic ASCII encoder stays
  stable during each call. The writer checks the bound method, its module,
  class, ASCII setting and live native escape helper. Ordinary replacement
  methods, shadowed type checks and replaced helpers use the original path,
  preserving their calls and failures. The checks cannot prove arbitrary
  runtime modifications safe. In-place code mutation, convincing imitations
  and hooks that depend on observing every standard encoder call are outside
  that assumption.

## Check a local build

In a temporary directory place this `rows.c` beside the public native
`build.py`. Set `NATIVE` to the original native directory and `HERE` to
this variant's directory. Run from the temporary directory with a fresh
output directory.

```sh
extension=$(python3 -B build.py out)
python3 -I -B -bb -X dev "$HERE/check.py" "$extension"
python3 -I -B -bb -X dev "$NATIVE/check.py" --load "$extension"
python3 -I -B -bb -X dev "$NATIVE/../audit/check.py" --module-file "$extension"
```

The local checks exercise distant moves, collisions, equal strings at
different addresses, changing offsets, large values, retained snapshots,
reference release, interrupted encoders and recovery after a helper change.
