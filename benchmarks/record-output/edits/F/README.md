# Exact JSON snapshots from edit notifications

A catalog, document editor or dashboard may already know which records it
changed. This encoder uses that information to avoid revisiting every value
on each save. It needs Python 3.10+ and the standard library.

```python
from candidate import make

encoder = make()
tags = ["sale"]
assert encoder.apply({"b": tags, "a": 4}, ()) == b'[["a",4],["b",["sale"]]]\n'
tags.clear()
assert encoder.apply({}, ()) == b'[["a",4],["b",["sale"]]]\n'
assert encoder.apply({"b": tags}, ("a", "b", "b")) == b'[["b",[]]]\n'
```

Every call removes the named records, applies the replacements and returns
the **entire** snapshot as plain ASCII bytes with one final LF. Names sort
by raw Python string order. Dictionaries inside values keep insertion order.
Each changed value is supplied in full. To save an in-place edit, submit its
name again. The encoder never keeps a caller-owned list or dictionary.

## How it works

- Initial loads sort raw names, then encode runs of 32 rows in batches.
  Complete rewrites can reuse the same ordering after checking membership.
  A failed lookup leaves the previous snapshot intact.
- Without a position map, sparse edits use binary search first among run
  endpoints and then among names in the chosen run. Each frame uses the
  original endpoints throughout. Removing a boundary key cannot redirect
  a later insertion. A write supersedes same-frame deletions of that name.
- A run opens into individual row texts on its first edit. Its row count is
  known. Every gap between adjacent rows contains `],["`. This pattern
  cannot overlap itself. Exactly one occurrence per gap therefore identifies
  all boundaries. If there is an extra occurrence, the JSON decoder locates row
  ends and the encoder slices the original text. This preserves even distinct
  raw names that escape identically, including a surrogate pair and the
  corresponding single Unicode character.
- A partial batch without removals that writes at least 32 names and at
  least one eighth of the live count can build a direct name-to-position
  map. Subsequent writes reuse it until an insertion, deletion or regrouping
  discards it. The one-time scan of names costs at most eight names per
  incoming write.
- For at least 32 partial writes, the encoder estimates row size from the
  previous reply length and the key count after removals. An estimate of
  32 to 511 bytes triggers groups of up to 128 edits in dictionary order.
  The same boundary check applies. On an ambiguous group it encodes that
  group and the remaining writes individually. These thresholds only choose
  a strategy. They never decide whether an edit is real.
- Row texts compare exactly. This distinguishes `false` from `0` and detects
  dictionary reordering. Empty frames and unchanged sparse writes reuse
  the immutable reply. On a change, the encoder joins the cached run bytes
  with fresh bytes for the affected runs.
- List shifts stop at 64 names per run. Excess inserts accumulate separately
  and are sorted together. Repartitioning targets 32 names and 16 KiB per
  run, isolates oversized rows and can merge small neighboring runs.

## Costs and limits

An empty frame takes constant time. Ordinary sparse frames pay for the
reported names, serializing the writes, opening or rebuilding touched runs,
and assembling the result. A changed reply generally requires copying all
output bytes. Resizing can also traverse the run index. Dense frames can
cost more than a fresh full encode, especially when a late missing key
invalidates a tentative complete rewrite.

Retained space is linear in live names and serialized data. The latest
reply, run bytes, opened row texts and optional position map can coexist.
Bulk loads and rewrites group by count, so the first edit of a large packed
run may process more than 16 KiB. The byte target applies when repartitioning.

Inputs must be complete notifications for plain acyclic JSON values with
string keys, lists, strings, booleans, null and integers of magnitude at
most `10**18`. Nesting is limited to 32. Lone surrogates are allowed. The
encoder assumes this contract and disables circularity checks. It reuses
the standard library's optional JSON accelerator when available and has a
portable encoder fallback. Use one instance per independent edit stream.

## Check

Run `python3 -B check.py` from this directory. The test rebuilds an independent
deep-copied state, sorts and serializes every snapshot with `json.dumps`,
and compares exact bytes. Cases cover aliasing and later mutation, old
replies, identical writes, escape collisions across run boundaries, nested
delimiter lookalikes, mass insertions, removals, very large rows and a
seeded edit stream. Wide batches exercise map invalidation and ambiguous
groups after a successful prefix. On CPython the test also checks caller
reference counts.
