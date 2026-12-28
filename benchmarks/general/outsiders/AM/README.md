# Following palette colors through a preview

Target AM provides a walk operation. An indexed image editor uses it to
track a selected color as the palette changes. A palette version is a
tuple whose entry at slot i gives the destination of that color after
one tick. A request names the version, starting slot and an absolute
tick count from 0 through 255. Return the final slot for every request
in order. Each walk starts at its own specified slot.

For example, the palette (0, 3, 1, 2) leaves slot zero fixed. The color
starting at slot 1 moves to 3, then 2, then 1 again. At tick 8 it is in
slot 2.

## Traffic

Each palette has 64, 128 or 256 slots. Slot zero holds transparency.
Three to six disjoint groups of three to nine colors rotate by one
position in their chosen order. Unassigned slots stay fixed. The
workflow example permits several links into one state. Here each slot
has exactly one predecessor and belongs to a short cycle. The editor
follows the same selected colors over successive preview frames.

* The ordinary job inspects four assets in turn. Each preview strip
  samples one representative per group at 16 frames.
* The adverse job scrubs eight thumbnails together. Each frame asks
  about two colors per thumbnail before moving to the next. A policy
  that retains only one version's index may have to revisit many other
  palettes before that index is useful again.

Each asset has its own initial offset of 0 to 31 ticks and a sampling
interval of 2 to 9 ticks. The payload includes the successor vectors
and requests alone.

## Specialist

On the first uncached walk, follow links until the budget runs out or
the starting slot returns. A return identifies a complete cycle. Store
one tuple of its slots and each slot's offset in a dictionary for that
version. A later walk from any of those slots reduces the displacement
modulo the cycle length. A walk that ends before returning yields its
current slot directly. This also covers paths that never return.

All dictionaries start empty on each call. A new cycle costs one walk
and one entry per slot. Cached queries use an expected constant number
of dictionary operations. Space beyond the answers grows with the number
of versions and the slots in discovered cycles, plus a temporary path
of at most 255 slots. Short walks on long cycles can repeatedly allocate
a path without establishing a reusable entry.

Run `python3 -B check.py /path/to/trial.py` to check the four generated
jobs, empty input, every supported tick count, a 257-slot cycle and all
successor maps on three slots.
