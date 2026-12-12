# Reusing serialized rows across snapshots

Use [RowCache](rows.py) to send a succession of complete snapshots when
many answers remain the same. It uses only Python 3.10+ standard libraries.

```python
from rows import RowCache

cache = RowCache()
answers = {b"v1": ["open", 2], b"v2": ["closed", None]}
table = {b"B": b"v1", b"A": b"v1"}
assert cache.encode(table, answers) == b'[["41",["open",2]],["42",["open",2]]]\n'
table[b"B"] = b"v2"
assert cache.encode(table, answers) == b'[["41",["open",2]],["42",["closed",null]]]\n'
```

Each call takes two dictionaries. The first maps raw byte paths to stable
byte IDs. The second gives the answer for each current ID. Answers are
strings, integers excluding booleans, `None`, or nested lists of these,
within the standard JSON encoder's limits. Treat answers as immutable.
Use a fresh cache when the meaning of any ID can change. An unchanged
ID can bypass the answer dictionary entirely. Use one caller at a time.

The output is exactly the following full encoding.

```python
import json

rows = [[p.hex(), answers[table[p]]] for p in sorted(table)]
text = json.dumps(rows, separators=(",", ":"), ensure_ascii=True, allow_nan=False)
wire = (text + "\n").encode("ascii")
```

## What gets reused

The cache copies the path table so callers can edit it between calls.
Equal tables return the previous immutable bytes. If just the IDs change,
the encoder replaces payload slots in the previous order. A path change
triggers a new sort. Moves and aliases still share payloads. Only current
IDs survive a successful call. A later return to a discarded ID requires
a new encoding.

For several new IDs, one standard JSON encoding interleaves their answers
with `False`. Splitting at `,false,` and trimming the outer brackets
recovers each answer. Strings can also contain that text. A delimiter
can overlap another only at its outer comma. Overlap with a real separator
would require a complete answer ending in `,false` or starting with
`false,`, impossible for the allowed types. Thus any collision produces
an extra piece. The split stops after detecting one extra piece and the
encoder then serializes those answers individually.

Checking for changes can scan the entire table. A changed snapshot still
requires joining the complete output. Keeping the last wire bytes, encoded
fragments and lookup tables costs additional memory. During encoding,
previous and new data can coexist. Cold calls, frequent moves and full
replacement of expensive values can cost more than full serialization.

## Check

Run `python3 -B check.py` from this directory. The tests compare exact
bytes and the set of ID lookups on generated snapshots, including 1,000
randomized updates, in-place edits, aliases, moves, reversions, empty
inputs, Unicode, delimiter collisions and failures.
