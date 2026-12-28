# Sizing print proofs for label artwork

A layout tool needs the number of pixels to allocate for each raster proof.
Each export specification gives the trimmed width and height in one unit,
the bleed on each edge in its own unit and an integer resolution. For example,
`2.000 x 1.000 in + 0.125 in @ 300 dpi` requires 675 columns and 375 rows,
or 253125 pixels. A fractional pixel along either axis requires a whole extra
column or row to avoid clipping the artwork.

Inputs use the displayed spacing and three decimal places on every length.
An inch equals 25.4 millimetres or 72 points. Internally, an inch contains
9,144,000 integer units. A thousandth of a millimetre, inch or point then
takes exactly 360, 9144 or 127 units respectively. The converter adds two
bleeds to each trim length, multiplies by the resolution and rounds each
axis up by integer division before multiplying the dimensions. Even with
bleed, each generated side needs fewer than 11000 pixels.

## Sharing calculations within a batch

The fast path indexes the distinct specifications in arrival order. The
suffix after the two dimensions completely determines how a length maps
to pixels. For each distinct suffix it combines the unit scale with the
resolution and the two bleeds with the rounding adjustment. Width and
height use the same conversion, so a dimension already measured along
either axis can be reused. Rotated artwork can share both measurements
even when the full strings differ.

If all specifications are distinct, the dictionary values are already in
request order. Otherwise a bulk lookup restores every requested position.
All tables belong to one call. With many different suffixes or few shared
lengths, the extra dictionaries and lookups can cost more than converting
each specification directly.

## Input coverage

A seed selects a starting point and small offsets for a grid of trim sizes.
An odd stride modulo 65536 visits distinct codes for more than the required
8192 steps. Four bleed options and four resolutions distinguish the upper
four bits. Within each such combination, two six-bit indices select strictly
increasing widths and heights. Thus distinct codes give distinct input
strings even when different dimensions produce equal pixel areas.
