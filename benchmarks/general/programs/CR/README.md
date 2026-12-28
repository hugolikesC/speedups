# Bulk projection of byte records

Read selected records in order, preserving every byte within each record.
The three entry points `direct(job)`, `strong(job)` and `optimized(job)`
all return a tuple of complete `bytes` results. Inputs use immutable bytes,
tuples and nonnegative indices with valid bounds. Widths are positive
byte counts. No numeric decoding or byte-order conversion is involved.

```python
from trial import optimized

# Four time steps, two stations, two bytes per station.
job = ("streams", 2, 2, b"ab12cd34ef56gh78")
assert optimized(job) == (b"abcdefgh", b"12345678")
```

## Jobs

`cases(seed)` generates four jobs in the order below. The additional
examples in `check.py` exercise other shapes and edge cases.

| Key | Payload | Result |
|---|---|---|
| first | `("streams", width, stations, data)` | One stream per station from complete interleaved time steps. |
| second | `("glyphs", row_bytes, height, columns, ids, atlas)` | One packed bitmap per requested glyph. Tiles are numbered across, then down. |
| third | `("rings", width, next_write, banks)` | One newest-first history per full, equal-capacity ring, crossing the wrap point. |
| adverse | `("mesh", width, pitch, indices, frames)` | One packed position stream per frame, taking the first width bytes of each referenced vertex. |

## Common transformation

The job specifies rows through its layout or explicit indices. A reader
takes a record width W and ordered byte starts. A Python range already
specifies its step D. For explicit starts the optimizer checks the endpoint
and verifies every successive difference before assuming regular spacing.
A constant start becomes one repeated slice.

When D is a nonzero multiple of W, reshape a memoryview into W-byte rows
and select every D/W rows. Row j starts at the requested first byte plus
jD. Negative steps reverse rows and preserve bytes within each row.
`tobytes()` materializes the ordered result. Within a job, each reader
reuses the last reshape only while source identity and alignment match.
No state persists between jobs.

The direct control joins ordinary slices. The strong control precompiles
a `struct.Struct` with explicit padding for regular layouts and uses
`operator.itemgetter` with slices for explicit indices. It also uses native
slicing for a single byte lane or a contiguous span. The optimizer falls
back to these paths for short selections, incompatible spacing or irregular
orders. The mesh reverses winding along a short seam near the end, so the
regularity test does nearly a full scan before falling back.

## Costs and limits

For K requested records, range discovery and a matching reshape take
constant setup space and work. Explicit indices take O(K) setup including
translation to offsets. A compiled unpacker or slice getter can retain
O(K) descriptors. For L requested bytes, all paths take at most O(K + L)
work per read. Bulk selection avoids a separate Python piece per record
and still copies the selected bytes. Ring assembly also copies up to two
pieces into one result. Misses can add setup work with no saving.

For arbitrary half-open ranges, `prepare(((a, b), ...))(data)` fuses adjacent
pieces, drops empty pieces and uses the same reader for equal-width runs.
Mixed widths use a compiled slice getter. This adapter retains no source.

Run `python3 -B check.py` here with CPython 3.10 or later. The checks use
independent reference implementations, both example seeds, reordered and
repeated selections, empty cases, saved results and small exhaustive ranges.
