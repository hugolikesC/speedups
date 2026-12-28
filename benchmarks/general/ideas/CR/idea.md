# Recognize a strided byte layout from ordinary slice bounds

A caller already gathering ranges from a flat buffer can keep the same
bounds and replace a loop of slices with one prepared operation. No schema,
record type, sample contents, reuse estimate or alignment hint is needed.

```python
from experiment import prepare

pick = prepare(((0, 2), (4, 6), (8, 10), (12, 14)))
assert pick(b"ab..cd..ef..gh") == b"abcdefgh"
```

## Contract and transformation

The input is an immutable tuple of K pairs of built-in integers. For every
source of exact type `bytes`, each pair must satisfy
`0 <= a <= b <= len(source)`. The result equals
`b"".join(source[a:b] for a, b in spans)` in value and type. Empty ranges,
overlaps, duplicates and order matter. All sizes must fit available memory
and Python buffer dimensions. Object identity is outside the contract.

Skip empty slices and fuse adjacent slices in **request order**. This preserves
the byte sequence even when an original element spans several fields.
A single run becomes a slice. For several runs, verify a common width W and
constant signed displacement D between starts, including the final width.
With D zero, repeat one slice. For nonzero D divisible by W, take a view
from the smallest start through the largest end. Reshape it into rows of W
bytes and select every D/W rows, then materialize once in row-major order.

For R runs the view has 1 + (R − 1)|D/W| rows. A positive step starts at
row zero and a negative step starts at the last row. Thus row j of the
selection starts at the original first start plus jD. Only row order can
reverse. Each row's bytes stay in order. Gaps require no intermediate copy.

## Costs and limits

Preparation reads no payload and inspects S ≤ K bounds once, keeping constant
live scalar state. One immutable plan is created. A match retains no
descriptors or source. A miss retains one reference to the supplied tuple.
There is no cache or invalidation pass. Rebuild when bounds change. Producing
the bounds themselves is common to all methods and may still cost O(K).

For L output bytes, a match uses O(1) Python descriptors per call and
O(L + 1) worst-case work. A strided copy still processes R selected rows
internally. Repetition can allocate one W-byte temporary. The two joins
take O(K + L) work, K list slots and either K byte slices or K sliced views
plus a root. The view join already avoids intermediate payload copies.

For B sources with matching bounds, the plan replaces BK Python pair visits
with S setup visits. One full discovery pass breaks even in visits at B=1.
Elapsed cost breaks even only if B times the per-call saving exceeds the
preparation cost. Different operations have different costs. A preexisting
typed slice or a direct one-off bulk copy may be preferable.

Below four bounds the plan immediately uses direct slicing and joining.
A bad width or step takes the same fallback as soon as detected. A three-byte
field every eight bytes fails at pair two. A shortened final field can waste
a whole pass before identical direct work. Irregular editing, one-use layouts
and tiny outputs offer no general time guarantee. A long stride can also
have poor locality.

## Reproduction and accounting

Run `python3 -B experiment.py` and `python3 -B check.py` here on CPython
3.10+. The demonstration checks exact outputs against both joins on five
different sources per layout. Setup is counted once. The table shows
temporary payload bytes for direct slicing and for the plan. The view join
uses zero temporary payload bytes throughout. Output bytes are common.

| Layout | K | S | Direct temp | Plan temp | Output | View join views | Plan views |
|---|---:|---:|---:|---:|---:|---:|---:|
| Sensor channel | 1,024 | 1,024 | 10,240 | 0 | 10,240 | 5,125 | 20 |
| Flip raster scanlines | 2,560 | 2,560 | 51,200 | 0 | 51,200 | 12,805 | 20 |
| Extract editor tokens | 512 | 512 | 10,225 | 0 | 10,225 | 2,565 | 0 |
| Repeat form label | 256 | 256 | 20,480 | 80 | 20,480 | 1,285 | 0 |
| Tiny | 2 | 0 | 20 | 20 | 20 | 15 | 0 |
| Incompatible pitch | 1,024 | 2 | 15,360 | 15,360 | 15,360 | 5,125 | 0 |
| Late mismatch | 1,024 | 1,024 | 10,245 | 10,245 | 10,245 | 5,125 | 0 |

Counters sum actual materialized payload lengths at Python operation
boundaries. Each byte copied into an intermediate and then into the result
counts twice. The reported joins have at least two proper slices of length
at least two, avoiding singleton and whole-source reuse. Four views cover
the root, subrange, reshape and strided selection. The script also counts
piece objects and list slots. These units exclude allocator internals,
arithmetic temporaries, instrumentation, hidden C scratch space and hardware
traffic. They establish no timing result.

## Related techniques

This combines familiar gather coalescing, detection of affine access
patterns, strided array views and reusable layout descriptions as in MPI
vector datatypes. The specific shortcut here is deriving the layout from
ordinary split ranges before using Python's built-in buffer operations.
