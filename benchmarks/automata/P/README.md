# Counting record starts in sensor imports

A capture viewer opens independent batches from a temperature logger.
Each reading is a JSON text prefixed by the record separator byte
`0x1e` and followed by LF. The viewer reports how many record starts
are present before anyone parses the readings.

This is a control for workloads with little reusable data. Of 83 edits,
71 replace the whole capture. The other 12 repair four interrupted
transfers. Each repair replaces a truncated final row, deletes a repeated
first row and inserts a missing reading in sequence.

## What the score means

The only state is 0. Every byte returns to 0 and contributes one for a raw
`0x1e` or zero otherwise. The answer is `(0, marker_count)` on any bytes.
An empty input gives `(0, 0)`. Adjacent markers each count. A bare marker
at the end counts even though its record is incomplete. The ASCII escape
`\u001e` contributes zero.

This count cannot certify that a transfer is complete. The duplicate
and missing rows cancel in the score, and the truncated row still has
its marker. The checks separately parse each repaired capture and verify
the sequence numbers.

```python
from workload import cases, special

initial, transitions, costs, edits = cases(1)["telemetry-imports"]
viewer = special(initial, transitions, costs)
for start, stop, data in edits:
    state, starts = viewer.replace(start, stop, data)
assert viewer.value() == (state, starts)
```

## Direct implementation

The specialist assumes the exact marker table. Setup and whole imports
retain the new immutable bytes and call `bytes.count` once. They take
linear work in the incoming length and need no second copy of the message.
`value()` returns the cached pair in constant time.

A local edit counts the inserted bytes. It also counts whichever is
shorter of the removed and surviving ranges, subtracting the removed count
from the old score or using the surviving count directly. Markers are
single bytes, so there is no correction at either join.

The first local edit builds a private bytearray from the surviving slices
and insertion. Later edits update that buffer in place, rebuilding when
more than half the old bytes are removed. A splice can still move or copy
the entire resulting buffer. Storage scales with the current capture.

## Reproduction

Run `python3 -B check.py` under Python 3.10 or later. The checker walks
the table after every edit, tests arbitrary binary content, interleaves
two viewers and checks retained answers after releasing a viewer.

| Seed | Versions | Bytes across all versions | Largest capture in bytes |
| --- | ---: | ---: | ---: |
| 1 | 84 | 4,280,279 | 58,840 |
| 2 | 84 | 4,300,041 | 58,990 |
