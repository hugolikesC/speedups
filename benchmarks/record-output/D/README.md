# Repairing sorted JSON snapshots

Run `python3 -B check.py` with Python 3.10 or later. Only the standard library
is needed. Create a separate encoder for each stream.

```python
from candidate import make

encoder = make()
assert encoder.encode({"z": 1, "a": 2}, {1: True, 2: None}) == b'[["a",null],["z",true]]\n'
assert encoder.encode({}, {}) == b'[]\n'
```

Each call supplies a complete dictionary of Unicode names to nonnegative
integer version IDs, plus a dictionary of values covering those IDs. Within a
stream, one ID must always mean the same serialized value, even if it leaves
and returns. Nested dictionaries preserve insertion order. Values are
strings, integers of magnitude at most 10^18, booleans, nulls, lists and
string-keyed dictionaries, with at most 32 levels of nesting. Cycles and
floats are excluded.

## Method

The first call sorts the original names and writes the full compact ASCII
document with one final line feed. Later calls with the same number of names
look up all previous names in sorted order. Successful lookups prove the
sets match. Equal version tuples allow reuse of the complete immutable result.

For sparse changes the encoder indexes row boundaries on demand. Every
adjacent pair of rows contains the four bytes `],["` at its boundary. This
marker cannot overlap itself. With n rows there must be at least n − 1
matches. Any extra match makes the split ambiguous, so the encoder rebuilds
the index from individually encoded rows. The same check protects batches
of changed rows. Escaped names never determine identity or sort order.

A repair joins untouched spans of the previous bytes with the replacements.
Temporary views allow a single final copy. For possible moves or copies, the
first and last changed IDs and a size estimate decide whether to build an
ID index. Each reused value requires an exact ID match. Insertions use
binary search in the old name order. Sorting edits before applying them
preserves whole runs even when several names enter the same gap.

## Costs and limits

For n names each snapshot needs at least a scan of the mapping. A cold sort
takes O(n log n) comparisons. With ordinary dictionary costs, k sparse
structural edits take O(n + k log n) work in addition to serialization and
copying. A changed B-byte result still requires producing B bytes. The first
repair after a full dump also scans the old bytes. Persistent storage is the
current document and O(n) name and version references, lengths and offsets.
The encoder retains no input dictionaries, payload objects or old views.

The strategy falls back to a full dump when at least half the rows require
fresh encoding, or structural edits touch at least a quarter of the previous
row count. The reverse index needs at least two changes and 64 previous
output bytes per change. These are cost heuristics. Small documents, frequent
renames, ambiguous markers or wholesale replacement can favour direct
serialization. No uniform timing gain is assumed.

The checks compare exact bytes with a fresh JSON dump and inspect retained
offsets. They cover sparse edits, copies, permutations, reintroduced versions,
very large IDs, input reuse, lone surrogates and distinct names with identical
JSON spellings.
