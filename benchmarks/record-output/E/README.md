# Full JSON snapshots with shared payloads

Use one encoder per stream. Every call takes a complete snapshot and returns
immutable ASCII `bytes`, including one trailing LF. Later calls leave earlier
answers usable. Python 3.10+ and the standard library are sufficient.

```python
from candidate import make

stream = make()
values = {7: {"state": "on"}}
assert stream.encode({"b": 7, "a": 7}, values) == (
    b'[["a",{"state":"on"}],["b",{"state":"on"}]]\n'
)
assert stream.encode({"c": 7}, values) == b'[["c",{"state":"on"}]]\n'
assert stream.encode({}, {}) == b'[]\n'
```

## Contract

The exact result for each snapshot is the ASCII encoding of
`json.dumps([[k, values[table[k]]] for k in sorted(table)], ensure_ascii=True, separators=(",", ":"), allow_nan=False)` followed by one LF. Raw names stay
distinct even if a surrogate pair and a single supplementary character
produce the same JSON escape sequence.

`table` is a plain dictionary of Unicode names to nonnegative integer version
IDs. The plain dictionary `values` covers every active ID and can contain
extras. **An ID must always mean the same serialized value within a stream.**
A change to the insertion order of a payload dictionary can require a new ID.
A producer can replace or mutate its dictionaries between calls. Finish each
call before changing inputs or starting the next one.

Payloads are plain strings, integers of absolute value at most 10¹⁸, booleans,
`None`, lists and string-keyed dictionaries. Nesting is at most 32 levels.
Floats and cycles are outside the contract. The encoder trusts these promises.
In particular, assigning changed content to a live ID can return stale bytes.

## How it works

1. Sort raw names using Python string order. Cache the ASCII JSON spelling
   with row punctuation for each name. When the size matches, a single
   `itemgetter` looks up all preceding names in sorted order. Success proves
   the key sets agree. A missing key or size change triggers a new layout,
   reusing spellings of surviving names. Changing the layout invalidates
   the previous result even when the ordered ID tuple stays the same.
2. Keep one encoded payload per active ID. A rename or a new alias can use
   the existing bytes. Drop IDs that lose their last alias, even when
   `values` still has them. Reintroduced IDs are encoded again. A substantial
   reduction in active IDs also rebuilds the storage dictionary to free space.
3. Alternate name prefixes and references to payload bytes, then join once.
   An exact repeat of the names and ordered IDs can return the last result
   directly if it was at most 64 KiB. Larger repeats join the pieces again.
   Empty snapshots clear the state.

For small sets of misses, encode each value separately. For five or more
misses, if a sampled value is a list or dictionary, encode groups of up to
64 payloads in a temporary JSON array. Between adjacent payloads insert an
empty string and the number `0.0`. The compact separator `,"",0.0,` is
unambiguous. Two adjacent unescaped quotes after a comma must delimit an
empty string. The following numeric token must then be an actual float,
which only the encoder can insert. Even a string containing the literal
separator has its quotes escaped. Splitting and removing the outer brackets
recovers exactly the individual payload bytes. The sample affects cost only.

## Costs and limits

With ordinary dictionary and set lookups, a stable layout takes a linear
scan of names. Changing the layout adds a sort and escaping work for new
names. Refreshing versions processes the old and new active sets and
serializes each newly active ID once. Rebuilding the result also copies
every output byte, including repeated payloads. Many aliases or reused
versions can save serialization work. Tiny snapshots, wholesale changes
and large outputs can leave little benefit or run slower than a direct dump.

Persistent storage covers current names, per-row references, distinct active
payloads and the last result only if it fits in 64 KiB. Temporary space
includes new layout or set data, a group of encoded payloads and the output
under construction.
The group limit counts values, so large individual payloads can still raise
peak memory. The encoder retains no input dictionaries or payload containers.

## Check

Run `python3 -B check.py` from this directory. It compares complete bytes to
a separate sorted-row `json.dumps` reference, checks input preservation and
keeps prior answers for later verification. Cases include aliases, reordered
and renamed keys, ID collisions, removals and returns, independent streams,
nested delimiter lookalikes, Unicode and lone surrogates, and large repeats.
