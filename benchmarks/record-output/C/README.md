# Adaptive JSON snapshots

Run `python3 -B check.py` with Python 3.10 or later. Only the standard library
is required. Use a fresh encoder for each independent stream.

```python
from candidate import make

encoder = make()
assert encoder.encode({"b": 7, "a": 7}, {7: True}) == b'[["a",true],["b",true]]\n'
assert encoder.encode({}, {}) == b'[]\n'
```

Each call takes a complete dictionary of Unicode names to nonnegative integer
versions and a dictionary of versions to values. Every live version must be
available. The producer must keep its serialized value identical throughout
the stream, including after deletion and reintroduction. Values are plain JSON
trees up to depth 32 with string keys, strings, nulls, booleans and integers
of magnitude at most 10¹⁸. Object member order matters. Floats are excluded.

## Choosing how much to encode

The answer is a compact ASCII JSON array of `[name, value]` rows followed
by one LF byte. Names are sorted before escaping. The first nonempty
snapshot uses one dump. The encoder keeps an independent copy of the
version table, the sorted names and the immutable answer. Equal tables
give the same bytes even after an insertion-order shuffle.

A changed snapshot can reuse rows. Three rotating probes can reject reuse
early. With no row cache and fewer than 32 bytes per previous row on average,
all three probes must match. Otherwise one match suffices to try. The encoder
then compares every current name and version. The maximum fraction of new
or changed rows is a quarter below 32 bytes, half below 96 bytes and two
thirds thereafter. Changed tables with fewer than eight names, shrinkage
by more than half or excessive churn use a full dump. These heuristics
affect cost only.

## Exact boundaries

Each real row boundary contains `],["`. This pattern cannot overlap itself.
For *n* rows the split is safe only when it finds exactly *n* − 1 occurrences.
One extra occurrence, even inside nested data or at the end of a string,
rejects the split. This check lets the encoder recover rows lazily from the
last full answer. A failed split of that answer triggers a rebuild from
current data, since old versions may already be unavailable.

One or two edits use individual encodings. Larger groups share a dump. If
boundaries are ambiguous the encoder inserts temporary `["",0.5]` rows
between pairs. The adjacent unescaped quotes after `[` must form an empty
string token. The following float can only come from the marker. Splitting
there removes every marker. Original Python names index the fragments,
even when distinct names escape to the same bytes.

## Costs and limits

Changed membership requires sorting and pruning. With fixed names, reuse
scans the table, serializes changes and copies the complete output. Retained
space is linear in the current table and output, including a second copy
of row content during reuse. No payload objects are retained. A shared
version under several names can still be encoded several times.

For small sorted tables, frequent renames or uneven row sizes, the extra
checks can make reuse slower than a full dump. The tests compare whole
answers and cached fragments against independent standard JSON dumps,
exercise transitions, and check input integrity and removal of retired rows.
