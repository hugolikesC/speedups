# Tile colors for a terminal preview

A tile editor exports one ASCII line per tile. The terminal preview needs a palette index for every line in order. A line ends in a hash sign and six hexadecimal RGB digits, with no trailing space. The panel and tile numbers identify the surface being painted. Several tiles can share a fill even when their records and the letter case of the digits differ.

For example, `panel 02 tile 0006 fill #5f87Af` gives the swatch key `5F87AF`. Its red, green and blue channels are 95, 135 and 175. These match cube levels 1, 2 and 3 exactly, giving palette slot `16 + 36*1 + 6*2 + 3 = 67`.

## Choosing the color

The preview reserves slots 0 through 15 for theme colors. Slots 16 through 231 form a cube using channel levels 0, 95, 135, 175, 215 and 255. Blue varies fastest. Slots 232 through 255 hold gray levels 8 through 238 in steps of ten.

The rule minimizes squared distance in the three byte channels, breaking ties by smaller slot number. This is a simple RGB metric with no adjustment for human perception. The direct conversion chooses the nearest level on each independent axis. The best gray is the one nearest the mean of the three channels. Only these two candidates need comparing. For instance, `040404` is equally far from black and gray 8, so black wins in slot 16.

## First request

The batch path decodes the last six bytes directly to three channel bytes. This key ignores case just as the uppercase swatch string does. A dictionary local to the call lets subsequent tiles with that color skip the palette calculation.

To defer setup, the first 39 distinct colors use the direct distance rule, one conversion per nonconstant band of the optional tables. This threshold is a heuristic. On the next miss, the batch builds three tables of 256 entries and one for all possible channel sums from 0 through 765.

For channel input x and palette level v, dropping the common squared input term turns minimizing error into maximizing `2*x*v - v*v`. The gray score for channel sum s is `2*s*v - 3*v*v`. Each expression is linear while the chosen level stays fixed, so integer ranges fill the tables. The cube tables also divide the slot calculation among the three axes. The combined value for either candidate is `256*score - slot`. One score point outweighs every slot difference, and equal scores favor the smaller slot. The low byte of the negated winner recovers that slot.

The dictionary grows with the distinct colors and the output with the tile count. All setup is local. A job ending just after table construction can pay for almost unused tables. A job with no repeated colors also pays for dictionary entries it never retrieves.

## Synthetic records and checks

The panel number and starting color vary with the seed. Each tile has its own number. The fill advances by an odd step modulo the 24-bit color space for each new swatch, so the first 8192 possible swatches are distinct. Repeating the swatch sequence leaves the tile records distinct.

The checks include hand calculations, separate distance checks for every table entry, a full palette search on boundary cases, and comparisons on reordered, repeated and mixed batches.
