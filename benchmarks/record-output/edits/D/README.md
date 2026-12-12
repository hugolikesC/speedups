# Patch sorted JSON snapshots from edits

`make()` creates one empty encoder. Each `apply(changes, removed)` takes a
complete edit notification. It removes the listed names, applies the writes
and returns the entire current document as immutable ASCII bytes with one LF.
No version fields or object identity checks are needed.

```python
from candidate import make

writer = make()
box = [1, True]
first = writer.apply({"z": box, "a": None}, ())
box.clear()
assert writer.apply({}, ()) == first
assert first == b'[["a",null],["z",[1,true]]]\n'
assert writer.apply({"z": box}, ("a", "z", "z")) == b'[["z",[]]]\n'
```

Use Python 3.10 or later with the standard library. Names are strings in raw
Python sort order, including empty names and lone surrogates. Values can be
strings, integers of absolute value at most `10**18`, booleans, `None`, lists
and insertion-ordered dictionaries with string keys. Inputs are ordinary
built-ins, acyclic and nested at most 32 levels. The encoder assumes this
contract. Every supplied value is serialized on the call. Mutating a value
afterward affects the snapshot only if the caller submits another write.

## Locating the old bytes

The index groups sorted raw names into pages. It stores the first name and
total width of each page. A row's width is the byte length of `[name,value]`
plus one delimiter. If preceding rows have total width A and a run ends at
cumulative width B, then `old[A + 1:B]` is exactly that run, including its
internal commas. The calculation also works at either end of the document.

A single replacement uses two binary searches and two short prefix sums.
For several edits, writes take precedence over duplicate deletions. The
encoder visits distinct keys from right to left. Every prefix to the left
still has its original width. Insertions occupy empty old intervals, and
the index defers changes to page membership until all positions are known.
The encoder collects views of untouched byte ranges and the new rows in
reverse order, then joins them with fresh separators. It never searches
the JSON text for a name. Two raw names may have identical ASCII escapes.

## Wider changes

For four or more writes, one call to the standard JSON encoder can produce
many rows. The batch interleaves a temporary marker `["",1000000000000000001]`
between rows. This exact token cannot occur in valid payloads. The adjacent
unescaped quotes after the opening bracket require a real empty string,
and the following integer exceeds the input bound. The marker is removed
before assembly. Arbitrary text containing the marker is safely quoted.

For an overwrite of the same set of at least 12 names, each page is encoded
as a unit. The old keys must all be present. A later sparse edit can measure
just the affected page using `JSONDecoder.raw_decode` for row endpoints.
Decoded values are discarded. Raw names and original byte slices stay
authoritative even when escapes collide.

Partial changes touching at least `max(12, n // 16)` distinct names can
materialize a dictionary of current row bytes to amortize wide rewrites.
This costs extra memory. The cache tracks current rows only. A full reset
drops it, as does substantial shrinkage. A covered old key set can be
replaced directly from the writes.

## Costs and checks

For n rows the target page size is the larger of 48 and the integer square
root of n. Oversized pages split. Fragmentation or a large size change can
trigger a linear rebuild of the index. Between rebuilds, one sparse edit
takes O(√n) metadata work with amortized dictionary costs, plus comparisons,
serialization and any deferred page measurement. Releasing a row cache can
also take linear time. A changed reply costs at least linear time in its
byte length. Empty notifications reuse the previous bytes. Wide edits
can scan the table, sort keys and retain an extra copy of current row data.
Alternating complete and partial rewrites can pay deferred parsing costs.
Small tables and many scattered edits can favor joining cached rows.

Run `python3 -B -bb check.py` in this directory. It compares every result
with a fresh `json.dumps` over independent snapshots, including shared
mutable data, nested key order, escaped-name collisions, simultaneous
deletions and writes, page splits, compaction and randomized edit streams.
