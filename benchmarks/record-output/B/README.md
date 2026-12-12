# Bulk JSON for changing snapshots

Use one encoder per stream. Each call returns the complete sorted array of
`[name, value]` rows as ASCII bytes with one final line feed. A version ID
must always denote the same serialized value within that stream.

```python
from candidate import make

encoder = make()
assert encoder.encode({"b": 4, "a": 4}, {4: [True]}) == b'[["a",[true]],["b",[true]]]\n'
assert encoder.encode({"a": 9}, {9: None}) == b'[["a",null]]\n'
assert encoder.encode({}, {}) == b'[]\n'
```

## Reusing the current snapshot

The encoder sorts the original names before escaping them. Equal table size
and a successful lookup of every prior name establish that the name set
is unchanged. If the version IDs also match in that order, the previous
immutable bytes are still exact.

Otherwise a template holds punctuation and quoted names in even slots.
Odd slots take encoded payloads by version ID, so different names can share
one fragment. All missing versions go through one payload encoding call.
Unreferenced versions are dropped. A returning ID can be encoded again.

After the first snapshot, if every ID is unique and more than half are new,
the encoder can dump the full rows directly and discard the fragment index.
It keeps using fragments if the available shared payloads account for at
least half the previous output size. This heuristic can cost an extra
rebuild when a burst of edits ends.

## Why the cuts are exact

JSON strings escape NUL. For an array of names or scalar values, raw NUL
can therefore separate the elements. Nested objects and arrays need their
ordinary punctuation. In that case the encoder inserts an empty string
and the finite float `0.0` between adjacent payloads and splits on
`,"",0.0,`. The two consecutive unescaped quotes following a comma must
delimit an empty string. They cannot close one string and start another
without a separator. The next token must then be an unquoted float, which
cannot occur in the input. A payload can contain the marker as text but
its quotes will be escaped. Neither synthetic item reaches the output.

## Limits and checks

Use plain string names, nonnegative integer IDs and complete snapshots.
Values may contain strings, booleans, null, integers of magnitude up to
`10**18`, lists and string-keyed dictionaries up to depth 32. Dictionary
insertion order matters. Floats and cycles are excluded. The encoder trusts
these conditions and does not validate version assignments.

Checking the names and IDs takes expected linear work. A changed name set
also requires sorting. Changed outputs require copying every output byte.
Storage includes the current lookup tables, fragments and result, with
temporary space for the bulk dump and joined text. Setup and splitting
can make a cold or frequently changing table slower than a direct dump.

Run `python3 -B check.py` with Python 3.10+ and the standard library. It
compares complete bytes, checks input preservation and exercises nested
delimiter text, lone surrogates, renames, shared IDs and reversions.
