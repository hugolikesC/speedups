# Meeting room equipment loans

An office directory recommends six rooms for a meeting at a fixed start
time. A room with no camera can still work if a nearby loan desk has one
available. A reservation elsewhere may shorten that loan. Each refresh
applies all reported changes before ranking the current room list.

## What a room can offer

Each item encodes a zone from 0 through 31 and the equipment missing from
that room. Its value is eight times the zone plus a three-bit mask. The
bits worth 1, 2 and 4 request a camera, speakerphone and display adapter.
Zero means the room is already equipped. Several rooms can share a
profile. They remain separate choices in the directory.

For zone 3 the fields are `open_3`, `camera_3`, `speaker_3` and
`adapter_3`. Each configured zone supplies all four fields. Values are
minutes of continuous availability from the requested start, from zero
to 1,440. The opening window applies to every room. The raw score is the
minimum of that window and the required loan windows. Once a zero is
found, further equipment checks cannot change the score.

Allow five minutes for setup. Offer as many complete 15-minute blocks
as fit, from zero to six. For example, a room needing a camera and
speakerphone with 120 minutes of access and loan windows of 85 and 67
minutes scores 67 minutes, or four blocks. A speakerphone revision to
76 minutes still gives four blocks. Ties favor earlier positions in the
current list. Return six zero-based positions in rank order, filling
from zero-block rooms if necessary. Previews do not reserve equipment.

## Traffic

Both streams span 32 snapshots of 16 zones. The ordinary directory
follows a walking route. Staff occasionally move the starting point,
add rooms or withdraw them. Most updates change one or two windows.
The adverse stream models workshop groups with different room priorities
and shorter equipment windows. Reservations change across many zones at
once and each group supplies a freshly ordered subset of rooms.

## Specialist and transfer

The conversion to blocks is nondecreasing. For any nonempty set of
windows, converting the shortest window gives the same answer as taking
the smallest converted value. The specialist therefore stores a block
count per field. A change within one block count requires no further
work on the zone. It records changes even behind a closed zone so the
correct equipment levels become visible on reopening.

For each changed zone the specialist rebuilds its eight profile values
once. A 256-byte translation table maps the ordered room bytes to block
counts. Searching those counts from six down to zero, and left to right
within each count, implements the exact tie rule without sorting.
Identical ordered counts justify reusing the position tuple even if the
room profiles changed.

When all six winners reach the maximum, the list through the sixth
winner suffices. If that prefix still has the same counts, no later
room can beat a winner or win an earlier tie. The implementation checks
this prefix even across insertions and reorderings. Below the maximum
a change at the very end can enter the list, so it checks the full
sequence instead.

A general runtime could use this prefix rule with a declared upper
bound and stable positional ties. Only membership in the maximum class
matters within a winning prefix. A maximum observed so far is insufficient.
Moving the conversion before a minimum also requires a known monotone
conversion. The byte table depends on the small profile space. Repacking
a changed list still reads its entries, and frequent prefix misses add
an extra check before ranking.

Run `python3 -B check.py` for both seeds, direct scoring and full sorting,
a hand-calculated sequence, all profile codes, conversion boundaries,
truncated streams and retained replies.
