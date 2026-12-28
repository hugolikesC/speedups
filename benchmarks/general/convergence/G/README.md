# Carrying halftone error across tile boundaries

A monochrome print renderer works left to right across each scanline. To
start the next tile it needs the fraction of a dot left over at the right
edge of the current tile. This calculation supplies one outgoing carry per
row, in order. Drawing the dots is a separate task.

## Raster rule

Pixel coverage runs from 0 for paper white to 255 for solid ink. Each
scanline starts with a carry from 0 through 254. At a nonzero pixel, add
the coverage. If the total reaches 255, print one dot and subtract 255.
At a white pixel reset the carry to zero so the next shaded area starts
independently. This can discard up to 254 units at a gap. Solid ink always
prints a dot and preserves the incoming fraction.

For example, a carry of 200 followed by coverages 100, 0, 240 and 40 gives
successive carries of 45, 0, 240 and 25. The next strip starts at 25.

`cases(seed)` builds a synthetic 384 by 96 pixel shaded print sample with
fine tonal variation and three thin white rectangular outlines. Each row
has its own simulated incoming carry. The table has one transition for
each of 256 coverages at each of 255 possible carry values.

## Manual calculation

`special(label, table, histories)` takes each pair of incoming carry and
coverage bytes in order. It locates the last white pixel and uses only
the bytes after it. With no white pixel, include the original carry and
the entire row. An empty row preserves its input.

The required sum is taken modulo 255. Every power of 256 has remainder
one modulo 255, so the integer formed from the remaining bytes has the
same remainder as their sum. The calculation uses this identity once per
row. The search and integer conversion can still touch the entire row.
Temporary storage includes the large integer and, for a partial row, a
slice of coverage bytes.

This shortcut depends on the specified reset and addition rules. It gives
no intermediate dot positions and assumes that rows exchange no error.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare
the table and the manual calculation with a pixel loop, including all
single transitions, all two-pixel patterns from a carry of 254, split
rows, empty input and retained answers.
