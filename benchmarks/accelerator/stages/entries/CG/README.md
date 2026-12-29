# Contact sheet placement for rotated media

A catalog applies the stored rotation and exports each image's display
size as a token such as `1080x1920`. A contact sheet layout routine accepts
these tokens and returns a placement in the form `widthxheight+left+top`.
It fits each image inside a 320 by 180 pixel cell without enlarging it.
Both sides use the same scale factor and round down to a minimum of one
pixel. When the unused space is odd, the extra pixel goes on the right
or bottom.

For example, a 1920 by 1080 frame rotated one quarter turn displays at
1080 by 1920. Fitting the height to 180 gives a width of 101.25 pixels,
rounded down to 101. The left margin is 109 pixels and the right margin
is 110, so the placement is `101x180+109+0`.

## Catalog records

Each unsigned 48-bit record holds, from high to low, a positive 16-bit
stored width, a positive 16-bit stored height, two bits for quarter turns
and a 14-bit catalog slot. Odd turns exchange the display axes. The slot
identifies the asset independently of its dimensions.

The synthetic catalog advances through consecutive slots modulo 16384.
They remain distinct throughout a batch of at most 8192 records. Display
sizes come from a 256 by 256 grid in eight-pixel increments. The seed
selects a starting point. An odd step modulo 65536 visits every grid point
before repeating. The step number is the record position modulo the
requested number of distinct sizes. The generator exchanges stored axes
for odd turns so rotation always recovers the selected grid point.

## First-batch implementation

Repeated display tokens have identical placements, so a general map can
share the second calculation. The handwritten batch path keeps the
dimensions numeric throughout. It drops the catalog slot and looks up
the remaining header in a fresh dictionary.

On a miss, the batch path compares the two scale limits by cross
multiplication. A rectangle that fills the cell width is determined by
its fitted height alone. A rectangle that fills the cell height is
determined by its fitted width alone. Two small lists hold the strings
already formatted for those cases. Even distinct source dimensions can
share a placement. Images smaller than the cell on both axes use their
original dimensions.

The dictionary holds one entry per distinct header, and the lists use
502 slots including unused zero indices. All three are local to the call.
Very short batches can pay for unused slots. Distinct headers that all
describe small images get little reuse and still pay for the dictionary.
