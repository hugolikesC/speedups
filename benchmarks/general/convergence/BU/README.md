# Temporal smoothing for a grayscale preview

A tiled preview blends each incoming pixel sample with the displayed gray
level. The old level and the new sample have equal weight. Round halfway
values up after every update, keeping one byte per pixel. A pixel with no
updates retains its original level. For example, starting at 9, samples
10 and 5 produce 10 and then 8.

`cases(seed)` returns one transition table and a tuple of independent
histories. Each row of the table represents a sample from 0 to 255. The
entry at the previous level is the next level. Each history pairs an
initial level with a byte string of samples in delivery order. The result
contains the last displayed level of every pixel in the same order.

The synthetic scene has 16 independently refreshed tiles with eight probe
pixels per tile. Their 128 starting shades span black to white, including
1 and 254. Tiles receive irregular numbers of updates, from nearly idle
to sustained refreshes. A burst of 1 to 24 updates shares a horizontal
shift of a gray ramp and an exposure adjustment. Individual samples have
small brightness fluctuations and clip to the byte range. Filtering is
per update, independent of elapsed time or neighboring pixels.

## Exact integer calculation

`special` follows the table for up to eight samples. For longer histories,
let x be the level entering the last eight updates. The final level is the
integer quotient of x plus an offset divided by 256. The offset is 255
plus the last eight samples weighted by 1, 2, 4, 8, 16, 32, 64 and 128
from oldest to newest. Each update adds the sample and one before dividing
by two. Expanding the nested integer divisions gives those weights and
the eight rounding terms sum to 255.

Because x is a byte, it can raise the quotient of the offset by at most
one. The required x is 256 minus the remainder of the offset modulo 256.
For a required output of at least t after sample s, the previous level
must be at least 2t minus s minus one. Apply this rule backward until the
threshold is always satisfied, impossible, or can be compared with the
initial level.

This calculation depends on the specified rounding rule and equal weights.
There is no explicit reset. Repeated samples of 127 preserve both 127
and 128 as distinct starting levels indefinitely. The method can inspect
an entire history and uses constant working space per pixel beyond the
ordered output.

Run `python3 -B check.py` here with Python 3.10 or newer to compare both
seeds, all single transitions and boundary cases with a forward replay.
