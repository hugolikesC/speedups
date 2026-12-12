# Whole-row JSON cache for edit notifications

Use one encoder for each collection of named records. The caller reports
every replacement, insertion and removal. Each call returns the complete
snapshot as immutable ASCII bytes with one trailing LF.

```python
from candidate import make

stream = make()
data = {"n": 2}
first = stream.apply({"b": data, "a": False}, ())
data["n"] = 3
assert stream.apply({}, ()) == first == b'[["a",false],["b",{"n":2}]]\n'
assert stream.apply({"b": data}, ("b", "a", "a")) == b'[["b",{"n":3}]]\n'
assert stream.apply({}, ("b",)) == b'[]\n'
```

## Contract

Python 3.10+ with the standard library is sufficient. Start empty and call
`apply(changes, removed)` sequentially. Remove the names in the tuple first,
ignoring missing names and duplicates. Then install the entries of the
plain dictionary `changes`. A write wins over a removal of the same name.

Names are Unicode strings, including empty strings and lone surrogates.
Payloads are strings, integers of absolute value at most 10¹⁸, booleans,
`None`, lists and string-keyed dictionaries, at most 32 levels deep. Dictionary
insertion order within a payload matters. Floats and cycles are excluded.
The caller can change supplied objects after each call. To change a saved
record, report its complete replacement.

## Method

Sort the initial names once in Python string order. Keep the raw names
and a parallel list of complete encoded `[name,value]` rows. This preserves
distinct names even when a surrogate pair and a single supplementary
character escape identically. Encode every write anew and compare existing
rows by bytes. Changing `0` to `False` or reordering a dictionary can change
JSON even when Python equality holds.

* An empty edit returns the last answer immediately. Missing deletions and
  identical writes also reuse it when the state stays unchanged.
* For up to 64 notifications on a populated collection, binary search
  locates each row. Replacements change only that slot. Inserting or
  deleting a name shifts list references.
  Larger edits use a temporary dictionary of cached rows and sort the
  resulting names once. Neither path re-encodes untouched payloads.
* Each row includes its following comma. During a single `bytes.join`, a
  temporary view hides the last comma without copying the last row first.
  The surrounding brackets and newline are separate constant fragments.

For five or more writes whose first value is a container, one JSON encoder
call can handle up to 64 rows. The choice affects cost only. After each row
the temporary array contains a float `0.0` and an empty string. A final
`null` gives every marker the same trailing comma. Splitting on `0.0,"",`
leaves each row's comma in place. The adjacent raw quotes after a comma
must delimit an empty string, so the preceding number is a structural float.
Only the inserted markers can have that form. Quotes inside strings are
escaped. This shortcut relies on the float-free input contract.

## Cost and limits

With 128 initial rows and 31 subsequent one-row replacements the encoder
serializes 159 rows across 32 replies. Full replay serializes 4,096. If all
rows are replaced each time, both serialize 4,096. These are operation counts.
A changed answer still requires joining all rows and copying every output
byte. Repeated full rewrites can be slower than direct serialization.

For `n` names, a sparse replacement uses logarithmically many key comparisons
plus encoding and comparing the replacement. A middle insertion or deletion
can shift a linear number of references. The large-edit path visits the
current names and uses additional temporary storage. The cache holds the
current names, encoded rows and latest complete answer. A group is bounded
by row count, so large individual values can still require substantial memory.

## Check

Run `python3 -B -bb check.py` in this directory. A separate implementation
deep-copies edits and rebuilds the full sorted JSON for every reply. Checks
cover mutable shared inputs, past answers, independent streams, duplicate
removals, re-additions, escaping collisions, marker lookalikes, group
boundaries, large final rows and seeded edit sequences.
