# Print proof labels for a still image manifest

Each row names a file and carries its print settings. The part after the
vertical bar is an ASCII job ticket with pixel width, pixel height and
clockwise rotation in degrees. The first stage extracts this ticket as
bytes. The second stage produces a label a print operator can read.

For example, `plate.tif|1800x1200@90` produces the ticket
`b"1800x1200@90"` and the label

`90 deg CW, portrait at 300 ppi, W 1200 px (101.6 mm), H 1800 px (152.4 mm)`

The print uses square pixels at 300 pixels per inch with no resampling.
Rotation is one of 0, 90, 180 or 270 degrees. A quarter turn in either
direction exchanges width and height. The orientation uses the rotated
pixel counts, so rounding cannot turn a nearly square image into a
square one. Each inch is 254 tenths of a millimetre. Adding 150 before
dividing the scaled pixel count by 300 rounds half up to the nearest
tenth of a millimetre.

## Sharing work within a manifest

Many frames can use one crop and rotation. Each file name remains
distinct. The generator cycles through the requested crop presets.
The two crop indices come from the low sixteen bits of a sequence with
an odd step. The underlying sequence has a period of 65536 pairs because
the step is coprime to 65536. Even the largest requested set of 8192
presets therefore has distinct dimensions.

The batch implementation reads the ticket directly as text. For ASCII,
equal ticket strings give exactly the same bytes. A local dictionary
stores the completed label for each ticket. On a miss, a second dictionary
shares measurements between any axes with the same pixel count. For
example, a width of 1200 pixels in one file and a height of 1200 in
another need the same conversion and formatting. This can save work
even when every whole ticket differs. The loop appends one label per
input in the original order.

Both dictionaries start empty and last for one call. They store one
entry per distinct ticket and one per distinct dimension respectively,
in addition to the output. For short jobs or batches with few repeated
dimensions, hashing and retaining these entries can cost more than the
conversions they save.
