# Counting squares in a two-colour quilt

A maker starts with a rectangular panel of light and dark fabric squares. Each tick adds one strip along the next outside edge. Two adjacent sides use one colour and the other two use the second colour. The four-strip pattern repeats. The seed sets the starting dimensions, colour split, first edge and first colour.

The state records width and height in squares, cumulative pieces of each colour and the number of shared edges. A new row uses the old width and increases height by one. A column uses the old height and increases width. A strip of length L adds L shared edges against the panel and L minus one within the strip.

Dimensions grow linearly, so piece and edge totals grow at most quadratically. The tally assumes uniform squares, complete strips and no wastage. It counts joined edges independently of stitching technique.
