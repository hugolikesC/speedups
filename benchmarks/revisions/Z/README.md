# Revision workload validator

Run `python3 -B check.py` from this directory with CPython 3.10 or later.

`validate(sample)` accepts a plain `(scan, merge, documents)` tuple or a one-entry
`cases(seed)` dictionary containing it. The dictionary form also checks that the
key has two or three lowercase ASCII words separated by single hyphens.
The two callbacks must be callable. Supply a plain list of 48–88 plain bytes
snapshots of at least two different lengths, each at most 196608 bytes and
totaling 1000000–8000000 bytes, inclusive.

```python
from validate import summary_bytes, validate

docs = [b""] + [b"x" * 22000] * 46 + [b"x" * 22001]
answers = validate({"byte-count": (len, lambda a, b: a + b, docs)})
assert answers == list(map(len, docs))
assert summary_bytes((True,)) != summary_bytes((1,))
```

The returned list contains the original whole-scan results in input order.
`summary_bytes(value)` checks the domain before returning
`ascii(value).encode("ascii")`. Plain integers of either sign with at most
128 magnitude bits, booleans, `None`, and plain bytes of length at most 128
are allowed. Plain tuples can nest four layers deep with 64 terminal nodes
in total. An empty tuple counts as one terminal node. Detected violations
raise `ValueError`. Callback exceptions propagate.

For every document and probe, repeat the scan, check both empty identities,
split into three pieces and compare both direct cuts, both intermediate
merges and both parenthesizations with whole scans of the corresponding
bytes. All comparisons use the encoded values. Local random generators
use seed 1 for document cuts and seed 2 for probes and their cuts. Probes
include empty, binary, repeated, alternating and pseudorandom data, with
every cut checked on probes up to 256 bytes, including all 256 byte values
in order.

For D snapshots totaling N bytes, validation uses O(D) callback calls
over O(N) input bytes plus a fixed probe suite. With linear scans and bounded
merge cost, time is O(N + D). Space beyond inputs and callback internals is
O(D) bounded replies plus O(maximum snapshot length) temporary bytes and
fixed probe storage.

Finite checks cannot prove universal merge laws or determinism. A single
sample cannot establish variation across seeds. Word brevity, the mix of
small and large changes and the size guidance for Python loops have no
specified numerical tests. Specialist behavior is outside this interface.
