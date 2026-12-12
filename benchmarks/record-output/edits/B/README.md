# Complete JSON snapshots from edit batches

Use Python 3.10 or later. Each call returns immutable ASCII `bytes` containing
a compact JSON array of `[name, value]` pairs and one final LF. The encoder
starts empty, removes the named keys and then applies the writes. Missing or
repeated deletions are harmless. A write wins over a deletion in the same call.

```python
from candidate import make

encoder = make()
payload = [1]
assert encoder.apply({"b": payload, "a": None}, ()) == b'[["a",null],["b",[1]]]\n'
payload.append(2)
assert encoder.apply({"a": True}, ("a", "missing", "a")) == b'[["a",true],["b",[1]]]\n'
assert encoder.apply({}, ("a", "b")) == b"[]\n"
```

## What gets reused

The encoder keeps raw names in Python string order. Distinct names remain
distinct even if ASCII escaping gives them the same spelling. A parallel
list alternates prebuilt row headers and serialized values, followed by the
closing brackets and LF. Only immutable names, encoded content and indexing
data survive a call. Reusing or changing a caller's list or dictionary has no
effect until its next explicit write.

For a full replacement, a cached `itemgetter` gathers writes in sorted order.
Equal counts and successful lookups prove that all old keys were replaced.
Small batches use binary search and splice inserted or deleted rows directly.
Larger partial batches build a position index on demand. If the key set
changes on this path, the encoder sorts again and reuses the surviving
payload text. Serialized comparisons preserve distinctions such as `true`
versus `1` and member order within a dictionary.

Empty notifications return the last complete reply immediately. Identical
replacements on a stable layout can reuse that reply after encoding. For
sparse replacements on tables of at least 128 rows, the first changed frame
builds groups of 64 rows. Subsequent sparse frames rebuild affected groups
and join the byte strings. A wider change or layout change discards the
groups. These thresholds are heuristics.

## Exact cuts in a batch

Each nonempty batch of writes takes one standard JSON encoder call for its
values. A single value is encoded directly. For a flat sequence of scalars,
a private raw NUL separates items. JSON strings escape all NUL characters,
so the cuts are exact. A separate flat pass builds quoted key headers when
the layout is created.

Nested values require a different boundary because the encoder also inserts
separators inside containers. Between consecutive values, the temporary
array contains an empty string and the integer `1000000000000000001`.
The exact cut is `,"",1000000000000000001,`. After a comma, the two adjacent
unescaped quotes identify an empty string token. Quoted text imitating the
cut would have its quotes escaped. The next token is an integer outside the
allowed input range, so no nested data can supply the cut. Splitting and
removing the enclosing array brackets leaves each original value's JSON.

## Costs and limits

- Supply every edit as a plain dictionary of string keys and values, with a
  tuple of names to remove. Use only plain strings, integers of magnitude at
  most `10**18`, booleans, `None`, lists and string-keyed dictionaries. Inputs
  must be acyclic with nesting at most 32. These are preconditions. The
  implementation skips circularity checks and does not validate the domain.
- For `n` live keys, small replacements take logarithmic lookup per name.
  Larger partial updates have expected constant lookup per name after a
  linear index build. Insertions can shift linear amounts of data. Rebuilding
  a layout can take `O(n log n)` comparisons.
- Encoding still reads all written values. A changed reply costs at least
  one full output copy. Current fragments, optional groups and the reply can
  hold several copies of the data, plus temporary space for the batch.
  No previous snapshots are kept. Cold starts, frequent key churn and large
  nested replacements can erase the benefit of reuse.

Run `python3 -B check.py` from this folder. The check compares every reply
with a fully reserialized deep copy. It covers all edit subsets on three
keys, escaped delimiters, Unicode collisions, mutable aliases, page
boundaries, key churn, randomized updates and retention of earlier replies.
