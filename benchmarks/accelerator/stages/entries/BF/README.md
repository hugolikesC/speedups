# LED wiring sort keys for display observations

A panel inspector labels each observation with a pixel coordinate. To review observations along the physical strip, it needs a sort key for each record. The strip runs across a 128 by 128 display, starting at the upper left and reversing direction at every row. Coordinates and strip positions start at zero.

The low 14 bits of a record hold its pixel number in row order. Higher bits identify the visit. For example, record 196741 contains visit 12 and pixel 133. The inspector shows `5,1` for column 5 on row 1. That row runs right to left, so the key is 128 + 127 − 5 = 250. Results stay in input order so the caller can attach each key to its record.

Synthetic visits cycle through k pixels. The starting point depends on the seed. A stride of 129 is coprime to 16384, so the first k offsets are distinct even across a wrap. Each visit has its own sequence number.

When many visits share a coordinate, a lookup by label can save repeated parsing and direction checks. With few repeats, building that lookup may cost more than it saves. The specialized batch path can skip text altogether when only keys are needed. Bit 7 indicates an odd row. Flipping the seven column bits on those rows computes 127 minus the column while preserving the row.

The batch path uses a temporary list before returning a tuple. That allocation can outweigh the saved work on small requests. The bit calculation depends on this panel width and wiring pattern. A view that also shows coordinates still needs to format the labels.
