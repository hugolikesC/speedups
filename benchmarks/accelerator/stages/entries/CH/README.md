# Centering video previews on a contact sheet

A catalog needs a placement rectangle for every clip in a grid of 256 by
256 pixel tiles. It receives a clip ID, clockwise rotation, stored frame
dimensions and the width-to-height ratio of a single pixel. The renderer
applies the rotation and places the preview at the supplied offset.

For example, `C42|270|720x576@16:15` describes a frame with non-square
pixels. Its display proportions are 720 times 16 by 576 times 15, or four
to three. A 270 degree rotation gives three to four. The resulting
`192x256+32+0` means a 192 by 256 preview starting 32 pixels from the left
and zero pixels from the top.

The format uses a nonempty ID without a vertical bar, a rotation of 0, 90,
180 or 270 degrees and positive integers for both dimensions and both parts
of the pixel ratio. The preview can grow or shrink without cropping. Its
longer edge fills the tile. The shorter edge rounds to the nearest pixel
with halves rounded up and a minimum of one pixel. An odd spare pixel goes
on the right or bottom.

## Sharing work within one request

The first stage drops the ID. Clips with the same remaining metadata need
only one calculation. The second stage corrects the proportions, accounts
for the rotation, scales and centers the image, and formats the rectangle.

The batch implementation splits each record once at the field separators.
It shares a pair of placements across every rotation of the same raster
and reuses parsed pixel ratios. Swapping axes preserves the scaled short
edge. This leaves only 256 possible edge lengths, so even different rasters
can share the same pair of formatted rectangles. The batch builds each pair
on demand, then uses the original shape and rotation to select a placement.

All storage starts fresh. Besides the output, storage grows with distinct
rasters and ratios plus a fixed table of short edges. On a small batch,
dictionary work and formatting both orientations can cost more than
computing just the requested rectangles.

## Synthetic records

An odd stride visits a grid of 128 widths and 128 crop heights without
repeating a grid point. Before any axis swap the width is always larger
than the height, so the longer dimension recovers the width column and
the shorter dimension identifies the crop within that column. Each
profile therefore has distinct stored dimensions. Records cycle through
the requested profiles in order, with a separate clip ID at each position.
