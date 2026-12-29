# Assigning cartons and shipping bands

A packing station receives text tickets. Each ends in a fixed 19-character
parcel tag such as `GP140x090x006/00175`. The preparation step drops the
ticket number and returns the tag as printable ASCII bytes. Many orders can
require the same packing instructions.

The first letter selects ground or air service (G or A). The second selects
normal or padded packing (N or P). Three three-digit sides in millimetres
can appear in any order. Five digits after the slash give the unpacked
mass in grams. Leading zeros are required.

## Packing rule

This example uses a synthetic catalogue and shipping policy. Padding adds
10 mm on each face and 40 g per parcel. The first stock carton that fits
wins. Sorting both sets of sides pairs the longest item side with the
longest carton side and so on. If any pair fails, there are too few carton
sides long enough for the corresponding item sides. Only right-angle
rotations are allowed.

The same nominal carton dimensions determine volume. Dividing the volume
in cubic millimetres by 6000 for ground or 4000 for air, rounding up, gives
a minimum mass in grams. The selected band is the smallest upper limit
covering both that minimum and the actual packed mass. An oversized or
overweight parcel returns `MANUAL`.

For the example tag, padding gives 160 by 110 by 26 mm. The thinnest carton
allows 25 mm, so the station selects C2. Its empty mass of 80 g brings the
packed mass to 295 g. The ground minimum is 408 g, so the output bytes
spell `GP-C2-500g`.

## Reuse in one batch

When two tickets differ only in their ticket numbers, a cache of finished
tags can reuse the whole answer. The batch version also shares work across
different tags. It indexes the service, padding and dimensions together,
leaving out the mass. Different shapes that need the same carton and
packing options share one table.

Each table omits bands below the minimum and subtracts the packaging mass
from every remaining limit. Five-digit strings sort in numeric order, so a
binary search on the original mass field finds the first inclusive limit.
Its label is already formatted. All tables start empty on each call. Short
batches or many unrelated shapes can leave the indexing and label setup
costs unrecovered.

## Ticket generation

A unique line number distinguishes tickets. Each requested residue selects
one of 8192 codes using an odd stride modulo 8192. The code selects a size,
service and wrapping combination, and load. For a fixed seed, the longest
side identifies the size, and mass increases strictly with load at that
size. The service and wrapping letters distinguish the remaining choices.
Thus different residues cannot collide after preparation.
