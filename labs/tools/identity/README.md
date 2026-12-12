# Exact identity for pure calls

Use only after independent authorization and a decision that the call is pure. Include every factor affecting the result in the five nonempty built-in strings and arguments. Take an isolated snapshot before keying and dispatch that same value. Do not mutate it while encoding or executing. Use this for functions that depend only on argument values, without observing Python object identities or shared references. A key is a lossless copy of the input data. Keep it in memory and out of logs.

From the parent directory the public Python 3.10+ interface is

```python
from identity import call_key, key_encoder, validate_json

args = {"item": [1, 2.0]}
validate_json(args)  # Optional. call_key also validates.
identity = call_key("example", "v1", "local", "demo", "test", args)
encode = key_encoder("example", "v1", "local", "demo", "test")
header, payload = encode(args)
assert header + payload == identity
```

The fields in order are `tool, version, scope, namespace, environment, arguments`. The optional keyword `order_insensitive=True` sorts string keys in every dictionary by Unicode code point. Use it only when object order is irrelevant. List order always matters. The two policies have separate keys.

The reusable encoder prepares the invariant header once and returns a pair of byte strings. The header is shared by every call through this encoder. The second element uses a fresh buffer for each argument tree. Tuple equality is exact, and joining the pair reproduces the contiguous key. Invalid input cannot corrupt a subsequent key. All three functions raise `ValueError` for values outside the accepted subset. It includes only exact built-in `None`, booleans, integers, finite floats, Unicode strings without surrogates, lists and dictionaries with string keys. Shared subtrees are treated as repeated values. Cycles are rejected. The caller supplies decoded values, so duplicate names must be handled before building a dictionary.

The bytes contain a format header, policy byte and six consecutive values. Distinct tags identify each kind, including integer sign and each of true, false and null. Strings use strict UTF-8, integers use unsigned magnitude, and finite floats use IEEE 754 binary64 preserving signed zero. Eight-byte big-endian lengths count string or integer bytes, list items or dictionary pairs. Each value therefore has a unique end and a unique decoding. Compare full bytes to decide equality.

Run `python3 -B -m unittest identity.test_identity` from the parent directory. Only the standard library is required.
