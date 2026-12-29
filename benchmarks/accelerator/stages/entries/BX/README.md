# Grid references for selected artwork pixels

A large artwork editor needs a tile label for each selected pixel. The
32,768 by 32,768 pixel image is stored as 256 rows of 256 square tiles.
Each tile contains 128 rows of 128 pixels. Both the tile order and the pixel
order within a tile run left to right, then top to bottom. A raw integer is
a zero-based pixel offset in this tiled buffer. The origin is at the top left.

## From a pixel to its label

The low 14 bits locate the pixel within its tile. The remaining 16 bits
give the tile number. The catalogue uses its four uppercase hexadecimal
digits as a text key. The first two digits encode the row, the other two
the column. The editor also shows a spreadsheet-style reference with
columns A through IV and rows 1 through 256, plus inclusive pixel bounds.

For example, offset 4,620,305 is pixel 17 within tile 282. Its key is
`011A`. Row index 1 and column index 26 give the following label.

`Tile 011A  AA2  X 3,328-3,455  Y 128-255`

## Shared work within one selection

The direct path formats each key, decodes it and builds the display text.
The batch path keeps the numeric tile number and splits it into two bytes.
Formatting the two bytes separately with two digits each reproduces the
catalogue key, including leading zeros.

Each distinct coordinate needs just one set of text fragments for its hex
digits, column letters, row number and pixel bounds. The same coordinate
has the same bounds on either axis. Even a selection covering thousands of
distinct tiles uses at most 256 such sets. A second lookup saves the complete
label for each distinct tile. Mapping the original sequence preserves the
position of every selected pixel, including repeats.

Both lookups start empty on each call. They hold at most 256 coordinate
entries and one entry per distinct tile, in addition to the result tuple.
On a small selection the setup and unused fragments can cost more than
direct formatting. When every tile differs, the complete labels consume
cache space without getting another hit.

## Synthetic selections

The seed chooses a starting tile and an offset within a tile. Selection
position i visits tile i modulo k relative to the start, wrapping at 65,536.
These k tile numbers are distinct for the allowed sizes. The local offset
advances by 131 modulo 16,384. Since the step is odd, all offsets in a run
of at most 8,192 positions are distinct. This keeps raw pixels unique even
when the selection stays in a single tile. Neither conversion path depends
on this traversal.
