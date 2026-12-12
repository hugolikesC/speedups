# Check scalar replies and per-name versions

Run from the repository root on Python 3.10+ with the standard library.

```sh
python3 -B benchmarks/pipeline/verification/check.py
```

The [check](check.py) generates short streams with a fixed tuple of unique
string labels. Each row is a tuple of integers, strings or nulls. It compares
the complete bytes of [four writers](../writers.py) and the [adapter](../A/adapter.py)
connected to the [packaged encoder](../../../speedups/snapshots.py). The
reference first binds each label to its scalar, sorts the original Python
strings and runs compact ASCII `json.dumps` with a final LF.

One test uses a literal answer as a second reference. The single character
`"\U00010000"` and the two explicit surrogate code points `"\ud800\udc00"`
have identical JSON escapes. In Python string order, `"\ue000"` lies between
them. Distinct integer payloads reveal a wrong pairing even when labels
print alike. All 24 permutations of these three labels and a NUL are
checked. Swapping two values with identical wire bytes also tests the
adapter's exact scalar tracking.

- The one-name stream contains all 784 ordered transitions among 28 values.
  They include both integer limits, numeric text, null, empty text, control
  characters, isolated surrogates and differently composed Unicode.
- Twenty-five widths include zero and both sides of block boundaries up
  to 257 names. Each position through width 33 and the first and last
  position of every larger block get isolated edits followed by reversion.
  Other steps swap neighbors across block boundaries, repeat an equal row
  in a new tuple and move aliases of the same string.
- An instrumented backend checks one call per valid row, exact active
  dictionaries, sorted names, initial positional IDs, fresh IDs for changed
  names and stable IDs for equal scalars. It retains submitted mappings and
  compares them to saved copies at the end of each stream. A wrong row
  length must raise `ValueError` in the adapter before it calls the backend.

The expected total is 3,291 documents per method. These are correctness
checks on finite synthetic streams. Some checks target this adapter's
specific ID allocation and dictionary ownership choices. The four direct
writers receive valid inputs only. No graphs, application data or timing
runs are involved.
