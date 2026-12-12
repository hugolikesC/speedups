# Reusing JSON fields in changing dictionaries

`objects.make()` creates an independent Python 3.10+ writer. Each call returns the entire compact UTF-8 object in the current insertion order, without a trailing newline.

```python
from objects import make

writer = make()
record = {"ready": 1, "name": "Café"}
first = writer.encode(record)
record["ready"] = True
record["ready"] = record.pop("ready")
assert writer.encode(record) == '{"name":"Café","ready":true}'.encode()
writer.clear()
assert first == '{"ready":1,"name":"Café"}'.encode()
```

Pass a plain `dict` with plain `str` keys. Values may be plain strings, signed 64-bit integers, booleans or `None`. Wrong types and subclasses raise `TypeError`. Out-of-range integers and surrogate code points raise `ValueError` or a subclass. The caller may reuse and mutate the dictionary between calls. Use each writer sequentially.

## How reuse works

The writer keeps an ordered sequence of fields and a lookup by key. Each field holds its validated value, escaped key prefix and complete encoded member. Commas and braces stay separate so members can move. A change in keys or order rebuilds the sequence in input order and retrieves matching fields by name.

For a stable layout, the writer checks each incoming key and value against its field. Only objects matching a previously validated type can reach equality comparison. This distinguishes `True` from `1` and avoids calling hooks on rejected objects. New strings go through `json.encoder.encode_basestring` and strict UTF-8 encoding. A late error discards partially patched state.

Unchanged input can reuse the last immutable reply. With at least 64 fields and at most one change per 32 fields on average, the writer groups members in blocks of 16 and rejoins only the affected blocks before building the full reply. This reduces the number of separate fragments in the final join.

## Costs and limits

Every cached call scans the dictionary. Changed replies require copying the full output. Storage scales with the largest record and includes fragments, the last cached reply and optional blocks. The writer keeps no caller dictionary or sequence of old replies. `clear()` drops cached content and resets the selection heuristic.

Frequent label changes or dense edits can favor full serialization. After two consecutive low-reuse updates the writer uses a checked standard encoder for up to 30 calls. It retries the cache early if output size more than doubles or falls below half the cached size. These thresholds are heuristics. Setup, extra copies and delayed adaptation can cost more than direct encoding on short or rapidly changing streams.

Run `python3 -B -bb -W error check.py` here or pass the path to the script from another directory. The tests cover 4,096 two-field transitions, reordering, sparse block boundaries, Unicode, hostile types, error recovery, independent writers, retained replies and reference release.
