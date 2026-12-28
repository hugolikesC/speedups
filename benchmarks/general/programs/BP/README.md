# Reusing byte transformations on the codes a job actually uses

A sprite may use only one bank of a scene palette. Two animation frames
that differ elsewhere give the same sprite. The same reasoning applies to
separator rules in a parts catalog and depot assignments for a local
delivery manifest. The benchmark tests all three, plus a small dense
image with unrelated palettes.

## Contract

`direct`, `strong` and `optimized` each take one immutable tuple
`(operation, path, tables, data, query)`. The path has 0–64 tables and
the output tuple of tables has 1–64. Each table is 256 bytes. The byte
at index x replaces code x. Both data and query are bytes. Apply the path
in order to both, then apply each output table independently. Return one
tuple in table order, including duplicate positions. Equal buffers can
share immutable storage.

* `render` returns the resulting buffer for each table.
* `search` returns the first offset of the mapped query in the mapped
  data, with Python's `bytes.find` semantics. Both operands use the same
  table.
* `cover` returns the distinct resulting byte values in increasing order,
  packed as bytes for each table. Use an empty query for cover and render.

For example, allowing underscores to match dashes changes the first match.

```python
from trial import direct, strong, optimized

codes = bytes(range(256))
alias = bytes.maketrans(b"_", b"-")
job = ("search", (codes.lower(),), (codes, alias, codes), b"Ab_C ab-c", b"AB-C")
assert direct(job) == strong(job) == optimized(job) == (5, 0, 5)
```

## Algorithms

All methods share the path across outputs. If the combined input exceeds
256 bytes they compose consecutive path tables using `f.translate(g)`,
which maps x to g[f[x]]. Direct uses built-in byte operations separately
for each output.

Strong constructs the exact set of codes occurring after the path using
`set` over both operands. Translate this alphabet through an output table
to obtain its dictionary key. Equal keys imply equality at every input
and query position, so one complete answer suffices per key. For cover,
the key already contains every resulting code. Dictionary equality checks
the full key. The memo lives for one call.

Optimized uses the same grouping but changes alphabet discovery. For data
of at least 512 bytes it takes a strided sample of 256–384 bytes and adds
all query codes. One built-in deletion pass removes those known codes
from the full data. Insert only the residual into a second set. These
sets are disjoint and their union is exact, even if sampling misses every
rare code. Short jobs use ordinary set construction. A single output goes
straight to Direct.

## Costs and limits

For n data bytes, q query bytes, s sampled bytes and d residual bytes,
discovery replaces n+q insertion attempts with s+q+d attempts, plus a full
n-byte deletion pass and a temporary buffer of up to n bytes. Projection
submits k keys, each as long as the alphabet of a ≤ 256 codes.
The shared path costs one pass per stage or 256 bytes per composition
plus a single pass. For u distinct keys, render and search translate the
operands u times. Search also performs u substring searches. Cover sorts
at most a codes per key. The dictionary holds up to u keys and results.
Every method materializes k output positions.

Dense input and periodic layouts can leave a large residual. If all keys
differ, grouping saves no output passes for render or search. Direct can
then avoid discovery entirely. The method requires deterministic,
length-preserving byte maps. It does not model context-sensitive rules.

Run `python3 -B check.py` here with Python 3.10 or later. It checks both
seeds against independent byte indexing, verifies retained replies, and
exercises empty data, query-only differences, missed codes, threshold
boundaries and maximum table counts. It prints discovery and size counts.
