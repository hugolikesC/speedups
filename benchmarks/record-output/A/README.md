# Whole-row JSON cache

Create one encoder per stream. Supply the full current table on each call. The
return value is immutable ASCII bytes, including exactly one final LF.

```python
from candidate import make

encoder = make()
table = {"z": 7, "a": 0}
values = {0: "new", 7: {"count": 2}}
first = encoder.encode(table, values)
assert first == b'[["a","new"],["z",{"count":2}]]\n'
table["a"] = 7
assert encoder.encode(table, values) == b'[["a",{"count":2}],["z",{"count":2}]]\n'
assert encoder.encode({}, {}) == b'[]\n'
```

## What makes reuse exact

The encoder saves a private copy of the name-to-version table, a dictionary of
whole encoded rows in sorted name order, and the current response. Equal tables
give the same sorted rows even if insertion order changes. In that case the
encoder returns the existing bytes without accessing the payloads.

When only versions change, the encoder copies the row dictionary and replaces
the changed entries. Updating an existing key preserves its position. When names
change, it sorts the original Python strings and rebuilds the dictionary. A row
survives only when both its name and version match. Two distinct names can have
identical JSON escapes, so the cache always uses the original strings as keys.

Each miss encodes a two-element array with compact ASCII JSON. The encoder
preserves payload dictionary order. Joining the rows with commas and adding
the outer brackets and LF gives exactly the direct dump, including an empty
table. Replacing the state releases dropped entries. Callers can keep earlier
outputs and reuse or edit their input dictionaries between calls.

## Contract and costs

Use Python 3.10 or later and the standard library. Calls on one instance must
be sequential. Tables map arbitrary Unicode strings to nonnegative integer
IDs. Every referenced ID must have a value. Within a stream an ID always means
the same serialized value, even after removal and reintroduction. Give changed
payloads a new ID. The encoder trusts this guarantee. Values are finite JSON
trees up to 32 levels deep, with string keys, strings, booleans, null and
integers of magnitude at most 10¹⁸. Cycle checks are disabled for this domain.

For `n` names and `B` output bytes, an unchanged call takes expected O(n)
time for table equality. An update with the same names takes expected O(n + B)
time plus the cost of encoding changed rows. Name changes add O(n log n)
comparisons. These estimates assume ordinary dictionary operations and bounded
comparison costs. The cache allocates O(n + B) space for references, row bytes
and one full response. It also keeps the current immutable names and version
integers alive. Very large IDs can add storage and comparison costs. During an
update, the joined body and the previous response can coexist with the new one.

Shared IDs under different names still require separate rows. Renames and
reintroductions after a drop cause misses. Even one edit rebuilds the full
response. A direct dump can win on a cold start or when many rows change.

## Verification

Run `python3 -B check.py` in this folder. The check compares exact bytes with a
direct full dump, checks input preservation and eviction, and exercises Unicode
escape collisions, insertion order, mutable inputs, independent streams and
extreme IDs. It covers all 4,096 ordered transitions between 64 small tables and
a deterministic stream of 512 additional snapshots.
