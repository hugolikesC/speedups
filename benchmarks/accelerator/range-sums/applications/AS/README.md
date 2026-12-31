# Counting colored pixels in concentric diamond rings

A pattern editor leaves the center tile blank and draws diamond rings around it. Ring zero contains the four nearest tiles. Ring r contains every tile whose horizontal and vertical distances from the center add to r+1.

The inner loop walks one quadrant from the positive horizontal axis up to, but excluding, the next axis. That gives r+1 slots. Four quarter-turn copies cover the ring exactly once.

Each tile holds a solid rectangular inlay. The seed chooses its starting width, ending height and two integer pixel increments. As the slot advances, the rectangle gets wider and shorter. The sum counts colored pixels across all copies. The three-ring example covers 540 pixels.

The model assumes square cells large enough for every inlay, with no clipping, overlap, outlines or antialiasing.
