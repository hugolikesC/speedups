# Tile distortion in an RGB565 preview

This application uses the BU energy operation to check how much color
information a thumbnail loses on a display with five red bits, six green
bits and five blue bits per pixel.

Each seed generates a 64 by 64 image with a diagonal color gradient and
a contrasting rectangle. Each channel starts at eight bits. The generator
rounds each value to the nearest representable level and rounds the decoded
level back to eight bits. A source holds the signed differences between
original and decoded values for one channel. The generator stores no sums.

The input assumes the renderer already supplies these residual planes in
Morton order. Interleaving the bits of x and y makes each aligned square
in the quadtree a contiguous interval. A query gives a channel and the
inclusive start and exclusive end of that interval. Its result is the sum
of squared errors for that channel in the tile. The output tuple preserves
tile order and red, green, blue order within each tile.

## Two views of the same image

The ordinary inspector requests the entire image, four quadrants, then
sixteen smaller squares. It also displays an 8 by 8 pixel tile grid within
one selected quadrant. These 111 queries revisit the same pixels at
different scales. Nested regions and disjoint siblings replace the small
movements of a scrolling window.

The adverse view draws a single error map from 64 separate tiles of
8 by 8 pixels each. Its 192 queries cover every sample once. Indexing or
maintaining previous totals can add work without eliminating a scan.

## Specialist and limits

The specialist receives a complete batch. If the sum of requested widths
is at most the total source length, it scans each interval directly.
Otherwise it sorts the distinct requested endpoints per source. Starting
at the first endpoint with total zero, it adds the contribution of each
successive gap and records the running total. Subtracting two stored totals
gives the requested sum. The same method handles arbitrary valid intervals,
including repeats and empty ranges.

The index stores one integer per distinct endpoint plus a dictionary per
source. Construction includes sorting and scans every sample between the
outermost endpoints of each requested source, even across unused gaps.
A global demand test can miss heavy reuse concentrated in just one plane.
Numeric scans also allocate a temporary tuple slice. Squared sums use
`math.sumprod` where available and mapped multiplication otherwise.

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or later.
It checks tile origins, ordering, exact result types and values for both
seeds against a separate oracle, with additional interval boundary cases.
