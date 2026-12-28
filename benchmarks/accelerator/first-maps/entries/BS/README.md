# Museum display box dimensions in millimeters

A museum is moving display box measurements from an inch-based catalog
to a gallery plan that reserves space in whole millimeters. The result
keeps width, height and depth in that order. Each axis rounds upward so
the plan reserves at least the recorded dimension. Any extra installation
clearance is a separate decision.

For example, `8 1/8 x 11 1/2 x 1 7/8` becomes `207 x 293 x 48 mm`.
The first side measures exactly 206.375 mm. A 10-inch side stays at
254 mm because it is already a whole number of millimeters.

## Catalog format

Each input has three positive whole or mixed numbers separated by
` x `. The catalog column supplies the inch unit. Fractional parts use
a single space after the whole number and a reduced fraction in eighths,
quarters or halves. Decimal measurements and other fractions are outside
this format.

Synthetic widths and heights start at 8 inches and have 256 possible
values each. Depth starts at 1 inch and has 64 possible values. All three
advance in eighths. The generator decodes a position on this grid into
the three coordinates. Its seed selects a start and an odd step. The grid
has 4,194,304 positions, a power of two, so the step shares no divisor
greater than one with the grid size. No position repeats before a complete
cycle. Each position has a distinct canonical spelling.

## Sharing work within one batch

The single-record conversion reads the numerator and denominator of each
fraction and uses the exact ratio of 127 millimeters to 5 inches. The
batch conversion uses the position of the fractional spelling in the
catalog's ordered list to count eighths. One eighth of an inch is 127/40
millimeters. Adding 39 to the integer numerator before dividing by 40
rounds up exactly, including at whole-millimeter boundaries.

The batch keeps one dictionary of formatted lengths shared by all axes.
Two different boxes can reuse a measurement even when it appears as the
width of one and the height of another. Across the generated grid the
possible sides run from 8 through 319 eighths. Even 8,192 distinct boxes
therefore require at most 312 side conversions. Every record still needs
splitting and formatting. The dictionary is discarded when the call ends.

Short batches with few shared lengths may gain little from the dictionary.
If entire records repeat frequently, remembering complete answers could
also avoid repeated splitting and formatting.
