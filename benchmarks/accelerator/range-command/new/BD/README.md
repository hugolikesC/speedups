# Total weight of diagonal edge masks

A renderer builds a mask for each integer radius from zero through n minus
one. Each scanline starts at column zero. Its right edge starts at the
radius and moves one pixel outward per line, through a final offset equal
to the radius. The edge has a fixed weight. Each pixel inward adds a fixed
ramp in weight units per pixel. The result is the total before normalization
or clipping.

Write s for radius plus offset. A scanline contains s + 1 pixels with
inward distances summing to s(s + 1)/2. Both quantities are symmetric in
radius and offset. Summing over the full square of index pairs, adding the
diagonal once more and halving gives the triangular sum. This yields
n²(n + 1)/2 pixels and n(n − 1)(n + 1)(7n + 2)/24 total distance.

The formula allocates no pixels. Very large atlases test integer arithmetic alone.
