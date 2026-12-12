# Checked JSON with one previous reply

`make()` creates a writer for plain dictionaries in Python 3.10 or later.
It uses the public standard library `JSONEncoder` and preserves insertion
order. Python may use its bundled JSON accelerator. No build, schema or
edit list is needed.

```python
from objects import make

writer = make()
row = {"city": "Zürich", "open": True}
assert writer.encode(row) == '{"city":"Zürich","open":true}'.encode("utf-8")
row["open"] = 1
assert writer.encode(row) == '{"city":"Zürich","open":1}'.encode("utf-8")
writer.clear()
```

Keys must be plain strings. Values may be plain strings, signed 64-bit
integers, booleans or `None`. Wrong types, including subclasses, raise
`TypeError`. Out-of-range integers and surrogate code points raise
`ValueError` or a subclass. Mutate the dictionary between calls only.
Use a separate writer for concurrent work.

When the field count matches, the writer compares fields in order with
its last successful snapshot. Identity checks work because all cached
scalars are immutable. Other comparisons require exact types first. This keeps
`True` distinct from `1` and blocks custom equality methods. A complete
match reuses the immutable bytes. A mismatch requires checking the first
different pair and the remaining fields. The matching prefix is already
valid.

The configured encoder serializes the entire dictionary on a miss.
Scalar values rule out cycles, so circular checks are disabled.
With `ensure_ascii=False`, strict UTF-8 conversion rejects surrogates.
Only a successful conversion replaces the snapshot. It stores ordered
pairs and one reply, never the caller's dictionary. Both `clear()` and an
empty input release this state.

Even hits scan the fields and may compare string contents. Changed records
pay for a new tuple of pairs as well as full serialization, so direct
checked encoding can be faster on streams with few repeats.

Run `python3 -B check.py` here to compare against `json.dumps` and exercise
order changes, dictionary reuse, Unicode, hostile types and error recovery.
