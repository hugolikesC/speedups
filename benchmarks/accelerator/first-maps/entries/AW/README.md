# Zoom tile counts for museum images

A museum prepares zoomable scans for an exhibit. Each image needs one file per 256 by 256 pixel tile, including partly filled edge tiles. The viewer starts at full resolution, halves each dimension with upward rounding and stops at the first level that fits in one tile. The result is the number of files across all levels. An image of 513 by 257 pixels needs six full-resolution files, two at 257 by 129 and one overview, for nine in total.

## Image metadata

One unsigned 32-bit integer holds the zero-based coordinates of the bottom right pixel. The high 16 bits store width minus one and the low 16 store height minus one. Both dimensions can range from 1 to 65536. There is no tile overlap or extra border. The largest square needs 87381 files.

The synthetic input generator walks the 30-bit integers with an odd step, so it visits every offset before repeating. The seed sets the starting offset using another odd multiplier. Splitting each offset into two 15-bit parts and adding 1024 to each gives distinct coordinate pairs for any requested batch. The calculations also support sizes outside this sample range.

## Reusing coarser grids

The single-image calculation follows the pixel dimensions at each level. The batch calculation keeps the last tile index on each axis. For a width of w pixels the last index is the integer part of (w minus one) divided by 256. Only the upper byte of each coordinate matters. Different image dimensions can therefore use exactly the same grid and file count.

Halving a dimension with upward rounding and then subtracting one gives the original last pixel index shifted right by one bit. The same shift works for the last tile index. If the indices are x and y, a level needs (x + 1) times (y + 1) files. The highest set bit of either index tells which levels still exist.

The batch computes up to three fine levels directly. If another level exists, shifting both indices by three gives a grid of at most 32 by 32 tiles. Its count includes all remaining levels. The same local dictionary holds whole counts and these smaller counts, since a grid has the same answer wherever it occurs. The order of lookup can change the work but cannot change the answer.

There is no table to prepare before the first image. A batch can retain up to 65536 grid counts, of which at most 1024 distinct grids can be reached by the three-level jump. Short batches with little sharing can spend more on dictionary lookups than they save. Repeated copies of one image still incur a mask and lookup for each position.

The checks use an independent calculation that doubles each tile's footprint in the original image. They cover every possible starting grid shape, boundary sizes, repeated and permuted inputs, and batches mixing two seeds.
