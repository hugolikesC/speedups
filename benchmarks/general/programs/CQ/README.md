# Repairing the changed span of a snapshot

A full preview is often requested after a small edit. Cache the last result
and find which records changed directly from successive input bytes. The
caller supplies complete snapshots in order. No edit log, previous results
or dirty flags are inputs.

## Contract

A job is `(operation, snapshots)`, with a tuple of immutable byte strings.
Each contains zero or more whole records. The result is a tuple with one
byte string per snapshot containing all converted records in original order.

| Operation | Input record | Output record |
|---|---|---|
| `rgb` | Red, green and blue, one byte each | One luma byte, `(77*r + 150*g + 29*b + 128) // 256` |
| `stock` | Stock, inbound quantity and target, one byte each | One byte, `max(0, target - stock - inbound)` |
| `time` | Minute of day 0–1439, unsigned little-endian 16-bit | Five ASCII bytes in `HH:MM` format |

For example, moving the second departure from 09:00 to 09:05 changes
only the second five-byte field.

```python
from struct import pack
from trial import optimized

job = ("time", (pack("<3H", 480, 540, 600), pack("<3H", 480, 545, 600)))
assert optimized(job) == (b"08:0009:0010:00", b"08:0009:0510:00")
```

## Methods

All three use the same conversion kernels. Direct renders every snapshot.
Strong memoizes aligned blocks of 16 records by their complete bytes in a
fresh 256-entry LRU. It joins the outputs, allowing reuse across positions
and nonconsecutive snapshots. The cache can hold every distinct block in
each generated job.

Optimized keeps one previous snapshot as a little-endian integer and the
corresponding output. Compare lengths first because zero extension can
leave the integer unchanged. For equal lengths, let `d` be the XOR of
the two integers. Zero reuses the entire immutable answer. Otherwise,
the lowest set bit of `d` is `d & -d` and its highest set bit is at
`d.bit_length() - 1`. Divide those bit positions by the input record width
in bits. Convert the enclosing interval and splice it between the unchanged
output prefix and suffix. Fixed output stride and independent record
semantics make this exact. Rebuild on resize or when the span covers at
least seven eighths of the input. Pages above 8,192 bytes use the direct
path and invalidate reuse.

The method needs linear input work for integer construction, XOR and bit
operations. These are multiword operations. It also copies output slices
and concatenates them, costing linear work in output bytes on a repair.
Beyond returned answers, temporary storage scales with one input and
output snapshot. The potential saving is in record conversions. A repair renders every
record between the two extreme changes. Two distant edits can force a
complete rebuild. The crossfade deliberately changes nearly every color.
Use direct rendering for known dense churn or very cheap kernels. This
method does not cover callbacks with cross-record state, variable output
widths or changing external settings.

Run `python3 -B check.py` here with Python 3.10 or later. It checks exact
ordered replies against a separate decoder and prints records rendered,
block probes, misses and patch kernel calls for seeds 1 and 2.
