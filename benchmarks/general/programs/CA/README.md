# Share work across overlapping views

Each job asks for ordered views of one immutable source. A view is a
half-open range of **output positions**. Transforming one position is pure
and independent of the requested boundaries. The source may have context
outside the view, such as the position just after a motion sample.

`cases(seed)` returns four jobs. Each payload is `(kind, data, requests)`.
Requests are a tuple of integer pairs with `0 <= lo <= hi <= N`. All
methods return one tuple of complete views in the original order.

| Kind | Source | Output for each view |
|---|---|---|
| `track` | N+1 integer coordinate pairs | Tuple of displacement vectors, each equal to the next position minus the current one |
| `html` | N ASCII lines | Tuple of individually escaped lines, including quotes |
| `rgb` | N triples of 8-bit channels | Bytes with one intensity per pixel, computed as `(77*r + 150*g + 29*b) // 256` |

For example, take positions `((0,0), (1,3), (5,2), (5,2))` and requests
`((1,3), (0,2), (2,2))`. The answer is
`(((4,-1), (0,0)), ((1,3), (4,-1)), ())`. The middle step belongs to two
clips and only needs to be derived once.

## Methods

* `direct` renders each view independently.
* `strong` uses a direct-index memo table. Every requested position is
  computed once. Each view checks its positions for missing entries and
  packs a slice of the table.
* `optimized` defers requests and shares **contiguous results**. It checks
  up to eight leading requests for overlap. If none is found it runs the
  direct path. Otherwise, within each batch of 256 requests it sorts
  indices by range, joins overlapping or touching ranges and renders each
  union once. Slicing at the original offsets recovers every view,
  including duplicates, nested and empty views. The output slot is the
  original request index.

For Q requests spanning R positions with multiplicity and U distinct
positions, direct performs R transformations. Strong performs U plus R
memo checks and initializes a table proportional to source size. The
merged path transforms the sum of per-batch union sizes, between U and R.
It needs O(Q log(min(Q, 256) + 1)) ordering work and O(Q) group discovery.
Final slicing can still copy O(R) entries or bytes. Beyond the output and
its construction, scratch holds at most 256 pending indices and storage
proportional to the largest rendered union. Each call starts empty.

The first three jobs vary the crop around several points of interest.
The fourth shuffles short, disjoint motion clips. Sparse requests favor
direct rendering. A disjoint prefix can conceal later reuse, and an
overlapping prefix can cause unnecessary sorting. Overlap across batches
can require recomputation. Transformations with view-specific state or
observable callback order need a different contract.

Run `python3 -B check.py` in this directory with Python 3.10 or later.
It checks both seeds against a separate oracle, enumerates small range
triples, exercises batch boundaries and misleading prefixes, and verifies
saved outputs after later calls.
