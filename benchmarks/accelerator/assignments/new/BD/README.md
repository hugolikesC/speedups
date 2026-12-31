# Sizing a panorama canvas

A stitching tool starts with one projected frame. Each tick adds a complete
ring of frames around the current square grid. The first four fields describe
the canvas in pixels, with right and bottom edges excluded. The remaining
fields give the pixel displacements for moving one column or one row.

Columns run right and slightly down. Rows run down and slightly left.
The westernmost frame therefore sits in the bottom left of the grid, while
the topmost frame sits in the top left. Applying the two displacements with
the appropriate signs extends each edge by the same amount per ring.

After t rings every coefficient has magnitude at most max(1, t), under 51
bits through 10^15 rings. The model assumes uniform translations with these
directions. It sizes a rectangular canvas without estimating alignment,
correcting lens distortion or allocating the image.
