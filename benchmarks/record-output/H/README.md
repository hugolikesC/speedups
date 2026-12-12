# Validate complete JSON snapshots

`audit.validate(stream)` checks a plain list of `(table, values)` tuples.
It returns a plain list of immutable bytes, one complete ASCII JSON line
per snapshot, including unchanged and empty snapshots. The only
dependency is the Python 3.10+ standard library.

```python
from audit import validate

stream = [
    ({"west": 7, "east": 7}, {7: {"z": 3, "a": True}}),
    ({}, {}),
    ({"north": 7}, {7: {"z": 3, "a": True}}),
]
assert validate(stream) == [
    b'[["east",{"z":3,"a":true}],["west",{"z":3,"a":true}]]\n',
    b'[]\n',
    b'[["north",{"z":3,"a":true}]]\n',
]
```

All input types must be exact built-ins. Each string name maps to a
nonnegative integer ID present in that snapshot's values dictionary.
IDs have no magnitude limit. Booleans are valid payloads and invalid IDs.
Payload integers range from `-10**18` through `10**18`. The other payload
types are strings, `None`, lists and string-keyed dictionaries. A path
may contain up to 32 payload containers, including an empty container.
Shared subtrees are allowed. Cycles are rejected.

Names sort by their original Python strings before escaping. Nested
dictionaries keep insertion order. Each ID's first compact ASCII JSON
representation is saved and compared byte for byte on every recurrence,
even when unused, renamed or reintroduced. This distinguishes `false`
from `0` and accepts different Python strings that escape identically.
Each call starts a new version history.

Wrong types raise `TypeError`. Invalid ranges, missing values, malformed
tuple lengths, cycles and version conflicts raise `ValueError`. Diagnostic
positions start at zero.

For a full benchmark stream, `audit.validate_workload(stream)` also requires
12 to 36 snapshots, 30 to 300 names each and 61,440 to 1,468,006 bytes
in total, counting every final LF. The core function accepts small
examples and empty streams.

## Checks and limits

```sh
python3 -B check.py
```

Tests use generated data and a separate writer that escapes UTF-16 code
units. They cover both size endpoints, invalid inputs, nesting, changing
versions, raw Unicode ordering, missing IDs and object sharing.

Validation is untimed. It retains the answer lines and one serialized
value per distinct ID. Keep inputs stable during validation. A materialized
list cannot reveal earlier edits already overwritten before the call.
