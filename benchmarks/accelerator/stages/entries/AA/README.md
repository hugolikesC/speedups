# Image tile counts for drawing sections

A viewer loads a large drawing in 256 by 256 pixel tiles. For each section of the drawing it needs the number of tiles touched by that section. Two section IDs can point to the same rectangle. Each request still needs its own answer in input order.

A record has 32 ASCII hexadecimal digits. The first 16 identify the section. The remaining 16 encode the left, top, right and bottom pixel coordinates, four digits each, most significant digit first. Coordinates run from 0 through 65535. Both ends are inclusive and the bounds must be ordered.

For example, `000000000000002A00FA0100020002FF` gives the rectangle `00FA0100020002FF`. It covers pixels 250 through 512 horizontally and 256 through 767 vertically. It touches tile columns 0 through 2 and rows 1 through 2, giving **6 tiles**.

## Reuse and batch conversion

The first stage removes the section ID. Equal rectangles then share a tile count, so a map can reuse the second stage even when all IDs differ. The second stage decodes the rectangle and takes the high byte of each coordinate. This is exactly division by 256 rounded down.

The batch implementation decodes all records together. It reads every sixteenth byte at four offsets to collect the four tile bounds. For each axis it packs the starts and ends into two integers, one byte per section, with the first section in the least significant byte. Every end is at least its corresponding start. Subtracting the two integers therefore gives each difference in its own byte without borrowing from a neighbor. Unpacking to the original length preserves zero differences.

The inclusive count adds one **after** unpacking because 256 would overflow a byte. If both differences are constant across the batch, every section needs the same tile count even when the rectangles have moved. Otherwise the function multiplies the two spans for each section.

The batch uses temporary storage proportional to the input length. Decoding IDs and packing integers can cost more than direct conversion for short requests. A small set of recurring rectangles can also favor a simple lookup table.

## Synthetic records

Each distinct rectangle starts in its own cell of a 128 by 64 grid. Its opposite corner is clipped to the canvas. Cycling through the requested number of cells gives exactly that many distinct rectangles, independent of the total number of section IDs. Conversion only needs the record format and ordered bounds.
