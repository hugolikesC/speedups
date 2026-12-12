# Send a complete sorted JSON reply after a change

`SnapshotEncoder` is useful when a caller already knows which versions of its records have changed. Each call returns a self-contained, compact ASCII document with one final LF. Old answers are immutable and can be retained.

~~~python
from speedups import SnapshotEncoder

send = SnapshotEncoder()
records = {41: {"state": "ready"}, 42: {"state": "busy"}}
names = {"west": 41, "east": 41}
first = send.encode(names, records)
assert first == b'[["east",{"state":"ready"}],["west",{"state":"ready"}]]\n'

# One changed name. Both names now refer to distinct versions.
names["west"] = 42
assert send.encode(names, records) == b'[["east",{"state":"ready"}],["west",{"state":"busy"}]]\n'
assert send.encode({}, {}) == b'[]\n'

# A different feed can start its numbering over after a reset.
send.clear()
assert send.encode({"new": 41}, {41: 7}) == b'[["new",7]]\n'
~~~

## When is reuse safe?

**One version ID must always mean the same serialized value within one stream.** Version 41 can be used by any number of names, but if a payload changes, including the order of its dictionary members, give it a new ID. Use a stream-wide ID, not a per-record revision number that different records may share. Use `clear()` or a separate encoder before reusing a numbering scheme. A changed value under an unchanged version can silently produce an old reply. The encoder deliberately skips reading unchanged payloads.

- Pass a complete plain dictionary mapping Unicode strings to nonnegative plain integer IDs. Pass a second plain dictionary with a JSON value for every active ID. Unused entries are fine.
- Use ordinary strings, booleans, null, integers with absolute value at most 10¹⁸, lists and dictionaries with string keys. Keep nesting within 32 containers. No cycles, floats, user-defined objects or callbacks.
- Use one caller. You can mutate the mappings between calls. Keep them stable until the current call returns. A raised exception clears the cache.
- The contract is a precondition. The encoder does not validate every field. To test your producer, compare a sequence to the reference below and check ID stability, including reintroduced values. The [standalone validator](../benchmarks/record-output/H/README.md) checks both.

~~~python
import json

def reference(table, values):
    rows = [[name, values[table[name]]] for name in sorted(table)]
    text = json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    return (text + "\n").encode("ascii")
~~~

## Costs

The common path looks up the versions in the previous sorted name order. Equal tuples can reuse the last complete reply. A small set of name changes can reuse unaffected fragments and a move can keep the encoded payload. When many records change together, the encoder can issue a single full encoding and discard the fragment table. The thresholds in [the code](../speedups/snapshots.py) are heuristics.

Reading all names and versions can still take linear time. Sorting new names can take more. A changed document requires assembling all of its bytes. Cached representations, indexes, a previous answer and a replacement can occupy memory simultaneously. For one-off replies, very small records, frequent total replacement or callers without stable versions, measure a direct encoding first.

The [original selection](../benchmarks/record-output/CHOICE.md) used a research encoder with optional interpreter internals and cycle checks disabled on validated data. The package uses the public JSON encoder, keeps cycle checks and clears partial state on failure. Check measurements for the package when planning a deployment.
