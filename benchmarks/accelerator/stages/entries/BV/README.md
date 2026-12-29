# Quadtree tile labels for image sample points

A viewer for a large scanned illustration receives pixel locations and needs
the label of the full-resolution tile containing each one. Distinct points
on a brush stroke can request the same tile. The viewer needs an answer for
each point in input order.

## Coordinates and labels

The image is a square 1,048,576 pixels wide. Its 256-pixel square tiles form
a grid of 4,096 rows and 4,096 columns. Each input holds a seven-digit x
coordinate, a comma and a seven-digit y coordinate. Both start at zero in
the upper left. The x coordinate increases to the right and y increases
downward. The converter assumes this format and in-bounds coordinates.

The first stage divides each coordinate by 256, rounding down. It numbers
the tiles across each row, starting at zero. The second stage follows a
quadtree from the entire image to the tile. Each of twelve digits selects
one quadrant. The top row uses 0 and 1 from left to right, and the bottom
row uses 2 and 3. Leading zeroes matter.

For example, `0000256,0000512` falls in column 1, row 2. Its tile number is
8,193. The first ten choices take the upper left quadrant. The last two
take the lower left and then the upper right, giving `000000000021`.

## First-batch implementation

The direct calculation reads one bit from each tile coordinate at each
level. The batch version keeps complete labels by tile number. A hit avoids
the entire traversal. The first tile uses the direct calculation so a
batch confined to one tile needs no other lookup table.

On the second distinct tile the batch version combines pairs of quadrant
digits into two-level paths, then combines pairs of those paths to cover
four levels. This builds a 16 by 16 grid of four-digit fragments. Each
successive group of four row bits and four column bits indexes one
fragment. Joining three fragments in order gives the same twelve choices
even if every point needs a different tile.

Both the table and the tile dictionary start fresh each call. Parsing
still visits every point. The dictionary needs one entry per distinct
tile, and the output needs one slot per point. Table construction can
outweigh the saved work on a short batch with just a few tiles.

## Synthetic samples

The seed sets the starting tile and pixel offset. The generator selects
k tiles at intervals of 4,099 in a grid of 16,777,216 tiles, then cycles
through that selection. The pixel offset advances by 257 per input
position modulo the 65,536 pixels in a tile. Both strides are odd and
both grid sizes are powers of two. Each stride would therefore visit
its entire grid before repeating. The k selected tiles are distinct,
and offsets stay unique throughout the supported 8,192 positions.
Conversion does not depend on this sampling order.
