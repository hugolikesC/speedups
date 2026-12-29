# Finding the storage cell for a canvas pixel

A tiled drawing canvas uses 256 by 256 pixel cells. Each cell has a
zero-based column and row in a 16-bit grid. The backing store identifies
cells by Morton number, also called Z-order. A brush or fill operation
needs the number for each pixel request in its original order.

In `00003,00005/012,034`, the first two decimal fields give the cell
and the last two locate a pixel inside it. The fixed widths make the
first eleven characters a complete cell address. All pixels in that
cell share one storage number.

## Conversion

The column contributes bits at positions 0, 2, 4 and so on. The row
contributes bits at positions 1, 3, 5 and so on. Reading the binary
digits of a coordinate as base four puts each bit in an even position.
Shifting the row contribution left once gives the odd positions.

In the example, column 3 has binary digits 11, worth 5 in base four.
Row 5 has binary digits 101, worth 17 in base four. Its shifted
contribution is 34. The two sets of bits are disjoint, so their union
gives cell number 39.

## Batch lookup

The handwritten batch version builds three dictionaries during the
request. A known cell needs just its address lookup. A new cell can
still share its column or row with earlier cells. The column and row
dictionaries reuse the corresponding bit patterns, including the row shift.
This works in any order because each contribution depends only on
its own coordinate. Zero is a valid contribution and a valid result.

For a batch with C distinct cells, X distinct columns and Y distinct
rows, the batch version spreads X + Y coordinates and combines C pairs.
It retains C + X + Y entries until the call returns, plus the ordered
output. A rectangular patch can share both axes even if every cell
occurs once. A short batch or a diagonal with fresh columns and rows
can favor the direct conversion because the lookups add work.

## Sample requests

The generator visits the first k cells of a patch up to 128 columns
wide and 64 rows high. Each sweep advances to the next local pixel,
wrapping within the cell. The seed sets the patch origin and starting
pixel. Each sweep visits distinct cells, and the allowed number of
sweeps is smaller than the number of pixels per cell. This keeps every
full address distinct while repeating the same sequence of cell labels.
