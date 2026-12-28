# Halftone carry at a tile boundary

A raster preview needs to start partway across a printed image. The
printer emits either one black dot or no dot at each printable position.
To match a full left-to-right render, the preview needs the rounding
remainder entering each row of the requested tile. It can discard all
earlier dot decisions.

## Row format

Each history contains the incoming remainder from an earlier strip and
the events before the tile. Ink levels range from 0 to 15. Add each
level to the remainder. If the sum reaches 15, emit a dot and subtract
15. The remainder stays between 0 and 14. A level of zero leaves it
unchanged, as does a full black sample.

A clipped gap separates independent printable spans. Event 16 represents
the gap and starts the next span at 7 units, the midpoint of the remainder
range. It emits no dot. The table encodes this operation as a constant
row. Each history returns one final remainder, in input order.

For example, starting at 12, level 6 produces a dot and leaves 3. A gap
sets the remainder to 7. Levels 13 and 12 leave 5 and then 2. The tile
therefore starts with 2 units.

## Generated input

Each seed produces 64 adjacent rows of a synthetic grayscale ramp with
grain. The preceding strip spans 1,280 to 1,536 columns. Two rectangular
cutouts at different heights leave some rows intact and interrupt others
once or twice. Each gap replaces its masked columns with one event.
The final printable run after a gap contains at least 400 samples.
Incoming remainders are independent draws over all 15 states.

## Manual implementation

Only the events after the last gap affect a row that contains one.
Otherwise the entire row contributes to the initial remainder. Each ink
sample adds its value modulo 15. The implementation treats the retained
bytes as a little-endian integer. Since 256 has remainder 1 modulo 15,
every power of 256 also has remainder 1. Reducing this integer modulo
15 therefore gives the sum of the ink levels modulo 15.

The reverse search, any suffix copy, integer construction and reduction
all count as work. A retained run of length n needs linear work and up
to linear temporary space, plus the ordered answers. This method requires
the specified additive transitions and modulus. It cannot reconstruct
the discarded dots or account for error passed to neighboring rows.

Run `python3 -B check.py` on Python 3.10 or later. The checks compare a
chronological table walk against the manual implementation for both
seeds, every one-event and two-event history, empty inputs and long rows.
