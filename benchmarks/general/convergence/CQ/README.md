# Reconstructing monochrome tile rows

A bitmap editor stores drawing commands for eight-pixel rows. An export
needs the final row from each log. Each row is a byte, with the leftmost
pixel in bit 7 and ink represented by 1. The input includes the starting
byte. Rows are independent and the output tuple follows input order.

## Commands and inputs

The table lists the 36 nonempty half-open spans of eight pixels in
ascending order of left edge, then right edge. Each span has three
successive codes, starting at zero. They set its pixels to ink, erase
them or toggle them with XOR. Code 108 reflects the entire row horizontally.
Only a full-width ink or erase command fixes every pixel outright.

For example, starting at zero, code 3 paints the two leftmost pixels,
giving 192. Code 108 reflects those pixels to the right, giving 3.
Code 2 toggles the leftmost pixel, so the final byte is 131.

Each seeded case has 80 synthetic logs. A log contains 36–47 bursts of
12–22 nearby spans. Each burst represents either a run of XOR differences
from a raster update or a series of marks with one solid brush. The
probabilities are 60% toggle, 20% ink and 20% erase. Within a burst the
cursor moves at most two pixels per command. At each burst boundary a whole-row
repaint and a reflection each have probability 1/32 and are mutually
exclusive. These are modeling choices. No image assets are required.

## Hand implementation

For a span operation, each pixel is kept, inverted or forced to a
constant. Its mapping is therefore `(x & keep) ^ offset`. The value at
zero gives the offset. XOR of the values at zero and 255 gives the keep
mask. The implementation derives these pairs from the supplied table
on every call.

Read a history backwards. The suffix seen so far applies
`(x & live) ^ bits` followed by an optional reflection. Start with all
bits live and zero offset. Prepending a span operation XORs `bits` with
`offset & live`, then intersects the live mask with the keep mask.
Prepending a reflection reverses both masks and toggles the final
reflection. When no bits remain live, earlier commands cannot affect
the answer. Otherwise the starting byte supplies the surviving pixels.

Setup is linear in the command count of the table. Each visited event
takes constant work and each history needs constant working space.
If some pixels are never overwritten, the entire log may be visited.
The representation relies on independent pixel operations and reflection.
It does not cover blending between neighboring pixels.

Run `python3 -B check.py` here with Python 3.10 or later. The checks use
chronological replay, an independent pixel interpretation of every
single transition, mixed commands, empty inputs and saved answers.
