# Complete JSON output without version IDs

Use [plain.py](plain.py) when a producer sends complete snapshots and
cannot tell you what changed. A new stream starts with `make()`.

```python
from plain import make

encoder = make()
snapshot = {"z": [1], "a": "x"}
assert encoder.encode(snapshot) == b'[["a","x"],["z",[1]]]\n'
snapshot["z"][0] = True
assert encoder.encode(snapshot) == b'[["a","x"],["z",[true]]]\n'
```

Supply a plain dictionary with string names and the JSON values from
the [study contract](../PLAN.md). Use plain lists, dictionaries with
string keys, strings, null, booleans and integers of magnitude at most
10¹⁸, to depth 32. This is a precondition. The encoder accepts in-place
changes between calls. Use one caller per stream and leave all inputs
alone while a call runs.

Every reply is a complete immutable byte string. The specification is

```python
import json

rows = [[k, snapshot[k]] for k in sorted(snapshot)]
text = json.dumps(rows, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
wire = (text + "\n").encode("ascii")
```

## How reuse works

A lookup built with `itemgetter` reads values in sorted name order. If
the count is unchanged and every old name is present, that order is
still valid. A missing or added name triggers a new sort.

The encoder groups adjacent rows. In the cached mode it checks the
complete ordered sequence of values in each group before reusing its
encoded fragment. If every group matches it can return the previous
reply. Otherwise it encodes the changed groups and joins the complete
document. Stripping only the outer brackets of a group gives exactly
the rows needed between commas.

For groups of long strings an immutable tuple can be compared directly.
The general CPython comparison uses all bytes from `marshal.dumps` format
2. [CPython's implementation](https://github.com/python/cpython/blob/3.13/Python/marshal.c#L451-L519)
keeps dictionary iteration order, type distinctions, list order and
Unicode with surrogate support. [Format 2](https://docs.python.org/3/library/marshal.html#marshal.version)
expands repeated references. The encoder never deserializes or persists
this data. Other interpreters and values outside the binary format's size
limits use compact JSON text as a separate type of comparison key.

A sample of up to four values guides group sizing. If the set of names
changes or many groups change, the encoder can switch to producing the
whole reply directly. It discards old fragments and keeps a rotating
sample of values as a comparison key. A matching sample invites a fresh
build of **every** group. A change outside the sample still reaches the
reply. Sampling only affects performance.

Memory includes sorted names, comparison keys, encoded fragments and at
most one complete reply. Old and new state can coexist during a call.
No caller-owned mutable values survive in the encoder. The work of
examining the input can be substantial. Sparse changes spread across
many groups, repeated layout changes and dense edits can favor a direct
encoder. There is no guaranteed speedup.

## Synthetic checks

From this directory with Python 3.10+ run the following.

```sh
python3 -B check.py
python3 -B check.py --calibrate
```

The tests exercise aliases, nested edits, Boolean and integer equality,
member order, unusual Unicode, changes missed by a sample, empty inputs,
different sizes, the portable fallback and 400 randomized updates.

The optional diagnostic uses eight snapshots of 192 names each. It
compares the specification above, a reusable standard JSON encoder
on sorted name-value pairs, and the cache. It measures construction
through disposal while retaining every reply. Generation and byte checks
are outside the timers. One warmup precedes all six method orders. The
printed medians are microseconds per eight-snapshot stream.

In one CPython 3.13.18 run, one changed name per update took 255 µs for
short arrays versus 524 µs for the faster direct control. At 48 edits the
cache took 632 µs versus 522 µs. These generated cases informed the design
and describe its tradeoffs. Test the full stream you intend to use.
