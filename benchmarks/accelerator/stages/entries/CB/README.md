# Quadtree labels for raster atlas selections

An atlas editor records pixel selections in a grid of 65,536 by 65,536
tiles. Each tile contains 256 by 256 pixels. The editor needs the
quadtree label of the tile containing each selection, in selection order.

In the record `00010002@057,091` the first two four-digit hexadecimal
fields give tile row 1 and column 2. The decimal fields locate pixel
row 57 and column 91 inside that tile. Rows increase southward and
columns eastward. The tile index uses the eight ASCII bytes `00010002`
as a key, so every pixel on that tile shares the same prepared value.

The label records 16 successive quadrants, starting with the largest.
Digits 0, 1, 2 and 3 mean northwest, northeast, southwest and southeast.
The example stays northwest for 14 levels, then goes northeast and
southwest. Its label is `0000000000000012`.

## One batch

The direct calculation reads one row bit and one column bit per level.
The batch implementation groups selections by the original eight
characters, which correspond exactly to the ASCII key. It formats a
label only on the first encounter with each tile.

To construct the label, the batch implementation reads the packed
address's binary digits as hexadecimal. This spaces the bits four
places apart. Column bit j now occupies position 4j and row bit j
occupies position 64 + 4j. Shifting a copy right by 63 drops the column
bits and places each row bit at 4j + 1. Combining the copies and keeping
the low 64 bits gives one hexadecimal digit per quadrant. Each digit
equals twice the row bit plus the column bit. Padding to 16 digits
preserves the leading northwest steps.

The dictionary lasts for one call and grows with the number of distinct
tiles. It can save repeated parsing and formatting on dense selections.
For a few selections or one pixel per tile, hashing and storing labels
can add overhead. The packing rule assumes exactly 16 bits per axis.

## Selection pattern

The seed chooses an origin in the middle half of each axis. A scan visits
k tiles in rows of up to 128, then returns to the same tiles at the next
pixel offset. Each tile receives at most 8,192 visits in a cycle of
65,536 possible offsets. This keeps records distinct even for a single
tile. The batch implementation accepts arbitrary order and repeated
records.
