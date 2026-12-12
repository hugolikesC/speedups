# Discover versions from complete JSON snapshots

[Tracker](discover.py) is an optional adapter for producers without version
IDs. It uses Python 3.10+ and the standard library. Use one tracker per
stream, paired with one encoder.

```python
from discover import Tracker

track = Tracker()
item = {"open": True}
table, values = track.prepare({"A": item, "B": item.copy()})
assert table["A"] == table["B"]
# Consume table and values before editing item.
item["open"] = 1
later, current = track.prepare({"A": item})
assert later["A"] != table["A"]
```

Each call accepts a plain dictionary mapping strings to the ordinary
JSON data in the [study contract](../PLAN.md). Use only built-in strings,
null, booleans, integers of magnitude at most 10¹⁸, lists and dictionaries
with string keys, to depth 32. Inputs must meet that contract. The adapter
does not perform a separate recursive validation pass.

Each call returns two new dictionaries. Values borrow the current input
objects, so finish encoding before mutating them again. Keep the output
bytes if you need a permanent record. Between calls you can rearrange,
replace or edit any input container, including nested objects shared by
several names. The tracker retains no caller-owned mutable objects.

## Why a reused ID is safe

For strings, integers and null, the comparison key is the immutable value.
A separate Boolean tag keeps true distinct from 1 and false distinct from
0. For containers on CPython the key is the complete byte string from
`marshal.dumps(value, 2)`. This [CPython implementation](https://github.com/python/cpython/blob/3.13/Python/marshal.c#L451-L519)
records Unicode with surrogate support, lists in sequence and dictionary
members in iteration order. [Format 2](https://docs.python.org/3/library/marshal.html#marshal.version)
predates object reference sharing. Two occurrences of the same mutable
child are examined separately.

The type tags, lengths and terminators make these records unambiguous
for the permitted types. The keys are compared in full by the dictionary,
even when their hashes collide. On other interpreters, or if the binary
format rejects a permitted size, the adapter uses compact ASCII JSON
text wrapped in a tuple, distinct from every other key type. Binary keys
stay in memory inside one interpreter and are never loaded or persisted.

Each current key gets the ID it had in the last snapshot, if present.
A new key takes a fresh, increasing integer. Equal keys can share an
ID across names. An ID retired after a deletion is never reassigned.
Distinct keys may still encode alike, for example a Unicode character
and an explicit surrogate pair with the same JSON escapes. Such a
missed opportunity for reuse is safe.

The cost includes revisiting every container even if nothing changed.
Storage scales with one snapshot's expanded payloads plus a counter.
Old and new keys can coexist during a call. A stream with many changes or
very cheap payloads may spend more on discovery and encoding than on
direct output.

## Check and calibrate

Run from this directory.

```sh
python3 -B check.py
python3 -B check.py --calibrate
```

The tests check every ID against all its earlier JSON bytes, including
nested in-place edits, member order, aliases, moves, a cleared snapshot,
Unicode, Boolean and integer changes and 500 randomized updates.

The optional calibration uses generated eight-snapshot streams of 96
names. One warmup precedes all six orders of the three operations. It
prints median microseconds per stream. Both preparation columns include
creating a tracker and preparing all snapshots. The second forces JSON
comparison keys for containers. The direct column separately produces
complete output with a reusable JSON encoder. Each call's results are
discarded. Inputs and checks are outside the timers.

Only direct output includes the final encoding. The other columns show
how much of that time discovery alone might consume. Measure preparation
and downstream encoding together before drawing a speed conclusion.
