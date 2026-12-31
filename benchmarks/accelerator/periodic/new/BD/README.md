# Counting stitches in a staircase shawl

One tick knits one row. The first three fields give the live widths of three colour blocks in needle order. Turning the work reverses that order. The last three fields count stitches already formed in each yarn, always in left, stripe and right order, including the plain foundation.

Each ridge has a shaping row followed by a plain return. Shaping adds one stitch at each outside edge. Once per repeat the stripe takes several stitches from the right panel. A later ridge gives the same number to the left panel. These staggered colour changes form a staircase.

With m ridges and a shift of k stitches, the panels gain m + k and m − k stitches per repeat. The stripe recovers its width. Both gains are positive, so widths grow linearly and cumulative counts at most quadratically. The model excludes yarn tension, cast-on and finishing.
