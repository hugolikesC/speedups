# Tile columns for oriented images

A viewer needs the number of tile columns across each full-resolution image in a batch. Each tile spans 256 pixels. Even one pixel left over after the full tiles needs another column.

The manifest packs four fields into a nonnegative 49-bit integer. Bit 0 indicates a quarter turn for display. Bits 1 through 16 hold the last stored column index, bits 17 through 32 the last stored row index, and bits 33 through 48 the image ID. Both indices start at zero. The viewer assumes that a turn exchanges the axes and that there is no scaling or cropping.

The first stage returns the displayed width. It adds one to the last column index for an upright image or to the last row index for a turned image. The second stage divides this width by 256 and rounds up. A 900 by 257 image needs four columns upright. After a quarter turn it needs two, with just one pixel in the second column.

## Shared widths and direct extraction

Different images can share a display width even when their IDs, heights and orientations differ. Grouping by width would allow one rounding calculation per distinct width. Here that calculation is small enough that building a lookup may cost more than the work saved.

The batch implementation takes the upper byte of the selected 16-bit index. This is the zero-based tile index of the final pixel, so adding one gives the exact count. The shift and mask exclude the other axis and the ID. Each record contributes one result in input order, without requiring a table or any knowledge of the input sequence. The list comprehension uses a temporary list before making the output tuple. That allocation can matter for very short jobs or when memory is tight. The byte extraction depends on the tile width and the inclusive coordinate format.

## Synthetic batches

The generator assigns consecutive IDs modulo 65,536, so IDs are distinct throughout a batch of at most 8,192. It chooses the displayed last column by stepping through 16,384 possible values with an odd stride. This visits every value before repeating. Using the position modulo k for the step number therefore produces exactly k displayed widths. The generator exchanges the stored axes for turned images so the choice of orientation preserves the requested width.

The first ID carries the low 16 bits of the seed minus one. When those bits match, the remaining 14 bits distinguish the starting widths. Different seeds therefore produce different first records in every nonempty batch.

The checks cover both orientations for every possible 16-bit selected index, partial tiles, repeated and reordered records, mixed batches and the empty input.
