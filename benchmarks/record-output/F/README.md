# Reusing JSON fragments across snapshots

Use one encoder for each independent stream of versions.

```python
from candidate import make

writer = make()
table = {"z": 4, "a": 2}
values = {2: None, 4: {"q": 1}}
assert writer.encode(table, values) == b'[["a",null],["z",{"q":1}]]\n'
```

Each result is a compact ASCII JSON array of name and payload pairs followed
by exactly one line feed. Previous results stay valid after later calls.

The caller supplies a complete dictionary of Unicode names and nonnegative
integer version IDs, plus a dictionary of payloads for at least those IDs.
A given version must always have the same serialized value within the stream,
including after disappearance and reintroduction. This includes insertion
order in nested dictionaries. Several names may share a version.

Payloads are acyclic JSON values made of strings, integers of magnitude at
most 10¹⁸, booleans, null, lists and string-keyed dictionaries up to 32 levels
deep. Calls are sequential. The caller may reuse and edit the input
dictionaries between calls.

## How it works

The encoder sorts the original names before escaping them. It remembers a
lookup for those names in sorted order. If the size matches and every lookup
succeeds, the key set is identical. Exact equality of the ordered version
tuples then proves that the previous immutable bytes are still valid.
Two different Unicode names can have identical ASCII JSON escapes, so
escaped strings never serve as keys.

For edits, the encoder can keep alternating fragments for row openings and
serialized payloads. With a fragment table present, up to eight additions
and deletions together can be spliced directly into the sorted layout.
A rename can bring its original payload along. When an edit looks like a
copy, the encoder can index existing fragments by version. Each lookup
still requires an exact match. Dense updates compare sets of version IDs.
When many distinct versions are new, one batch serialization avoids filling
a fragment table. A later shift back to reuse can rebuild that table.

The standard library handles ASCII quoting. A reusable compact writer uses
the optional CPython JSON accelerator when available and falls back to
`JSONEncoder.encode`. Cycle checks are disabled under the input contract.

## Costs and limits

An unchanged snapshot still requires checking every name and version.
New layouts can require a full sort. A changed result takes a full output
copy even for a one-byte edit.
The encoder retains only the current layout, version tuple, optional fragments
and most recent bytes. Storage grows with the current row count and output
length. The selection thresholds are heuristics. Sorting, rebuilding fragments
or copying a large output can outweigh the savings.

Run the independent byte comparisons with Python 3.10 or later.

```sh
python3 -B check.py
```

The checks exercise both writers, test 4,096 transitions over three names
and cover recycled objects, lone surrogates, colliding integer hashes,
shared versions, deep payloads, removals and returns.
