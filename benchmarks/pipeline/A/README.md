# Stable versions for full output tuples

`make(encoder_factory, names)` binds a versioned JSON encoder to a fixed tuple
of distinct field names. Call `.encode(output_tuple)` with the complete current
values in the original name order. The adapter discovers changes itself and
calls the encoder once per frame, including unchanged frames.

The factory takes no arguments. It returns a fresh object whose
`encode(table, values)` method accepts a dictionary from name to version ID and
a dictionary from ID to scalar. The encoder treats both maps as read-only and
returns immutable ASCII bytes containing compact JSON rows in Python name order
with one final LF. The adapter returns those bytes directly.

This example uses the local test double. Run it in this directory with Python
3.10 or later.

```python
from adapter import make
from check import RecordingEncoder

names = ("z", "a")
encoder = RecordingEncoder(names)
stream = make(encoder.factory, names)
first = stream.encode((3, None))
assert first == b'[["a",null],["z",3]]\n'
assert stream.encode((3, "ok")) == b'[["a","ok"],["z",3]]\n'
assert stream.encode((3, None)) == first
```

## Version rule

The initial ID of each name is its position in the input tuple. Pairing names
with positions before sorting keeps the binding correct for unsorted names,
including distinct Unicode strings that have the same JSON escapes. Replacing
an ID at an existing dictionary key preserves sorted insertion order.

Each name owns one current ID. Equal consecutive scalars at that name keep
their ID. A change retires the old ID and consumes a fresh integer from a
monotone counter. A reversion after an intervening change gets a fresh ID too.
Two names with identical values remain independent, so changing one cannot
invalidate the other. Each issued ID denotes exactly one scalar for its entire
lifetime, even after the adapter discards it.

The input contract allows only exact built-in strings, integers of magnitude
at most 10¹⁸ and `None`. Booleans, bytes, floats and mutable values are outside
this domain. These restrictions make Python equality exact for the supported
scalars and allow reuse of an identical immutable tuple. Distinct tuples are
compared by value. Supply one tuple element per name and use one stream per
encoder instance.

## Cost and limits

For `n` fields, construction sorts once in O(n log n) comparisons. The first
frame builds the value dictionary in O(n) work. An identical tuple object
needs only a constant-time check. A distinct but equal tuple can take up to
`n` scalar comparisons. On any change the adapter copies both maps and scans
the paired fields. That adds O(n) dictionary and iteration work plus equality
costs. Each changed field gets one replacement ID. Previously submitted maps
remain intact.

The adapter retains O(n) references to current state plus its counter. The
integers used for versions grow in bit length with the total number of changes.
The supplied encoder has its own costs on every call. Broad changes, long
string comparisons or inexpensive direct serialization can outweigh the
benefit of stable IDs. Equal values in different fields share no version.

## Verification

Run `python3 -B -bb check.py` or pass the script path from another directory.
The test double serializes every field from scratch and checks a history of all
issued IDs. Only the tests keep this history. A separate full JSON dump checks
every returned byte. Tests include independent streams, Unicode escape
collisions, both integer limits, 729 ordered transitions and 1,024 four-field
replacement frames. The last test issues 2,050 IDs across 4,096 field
positions. This count measures version assignments. Runtime depends on the
encoder and actual changes.
