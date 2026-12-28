# Blanking calibration channels in instrument recordings

This application uses the `clear` operation from target AD. A recorder
stores one unsigned 24-bit little-endian reading and a one-byte channel
number per slot. A replay tool blanks the readings from a board undergoing
calibration. It sets all four bytes to zero for channel numbers in the
inclusive range, preserving the position of every other sample. Channel
zero denotes an empty slot. The result is the entire recording as bytes.

## Two acquisition modes

A local seeded generator models 6–10 boards with eight channels each and
160–200 scans. Each channel follows a bounded random walk over the
recording. Board numbers start at zero. Board b supplies channels
8b + 1 through 8b + 8. Both inputs use the same readings in the same
per-channel order and omit the same board.

- **Ordinary.** Each board buffers 8, 12 or 16 scans before transferring
  its block. The recorder drains the boards in order, including any partial
  final batch. The omitted board occupies a contiguous block per batch.
- **Adverse.** The recorder collects one port from every board before the
  next port. Each omitted slot now stands alone. The number of readings
  and the amount of data to blank stay fixed.

The decision field identifies an instrument channel. Its recurrence comes
from the bus schedule. This gives a different test from image transparency
because isolated matches can still follow a regular stride.

| Seed | Slots per recording | Blanked slots | Buffered runs | Interleaved runs |
| --- | ---: | ---: | ---: | ---: |
| 1 | 9,312 | 1,552 | 13 | 1,552 |
| 2 | 15,840 | 1,584 | 25 | 1,584 |

## Specialist and limits

`special(payload)` supports any complete four-byte recording with the
`clear` contract. It projects the fourth byte and builds a fresh 256-byte
selection table. The first two selected runs suggest a pitch. If the first
run fits inside one period, the method compares the flags with a shifted
view across all complete periods. Equality proves that each period has the
same selected positions. The readings themselves may differ.

For a verified pattern it chooses the smaller number of slice assignments
between one contiguous write per period and one strided write per byte
position in the selected run. It locates residual runs individually.
A failed check falls back to that same scan over the full flag buffer.
No schedule metadata or prior recording is required.

A dropped slot or a changing scan order can invalidate the proposed pitch.
In that case the extra comparison may cover most of the buffer. Projection,
checking and output construction take linear worst-case work and space.
The specialist handles only this operation and uses byte offsets. The
AD controls require a four-byte native unsigned int for this layout.

Run `python3 -B check.py PATH_TO_TRIAL_PY` in this directory with Python
3.10 or later. The check compares the complete bytes from each method with
an independent record loop on both seeds and on boundary cases.
