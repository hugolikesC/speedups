# Tile counts for a museum image viewer

A collection manager wants to estimate the number of tile files before building a zoomable image. The viewer keeps the original resolution and repeatedly halves each dimension, rounding up, until the image is one pixel. Each level uses a grid of 256 by 256 pixel tiles without overlap. A partially filled edge tile counts as one file.

Each nonnegative integer stores width minus one in the high field and height minus one in the low 20 bits. The synthetic sizes range from 512 to 33,279 pixels per axis. Width offsets advance by 509 modulo 32,768. This odd step visits every offset before repeating, so all 8,192 requested records can be distinct. Seed bits change the offsets on both axes. Neither counting method relies on this order or uniqueness.

## Sharing work between different sizes

`convert` counts the grid at each resolution. `fast` works directly with tile counts minus one. For a width w, the number of columns minus one after j reductions is `(w - 1) >> (8 + j)`. Rounding a positive width up after each halving and then up to whole tiles is equivalent to rounding up once by the combined divisor.

The first shift drops eight bits from each field. A mask keeps the two coordinates separate. Sizes with the same pair now have the same sequence of grids until both coordinates become zero. For a larger original, the longest side at that transition is between 129 and 256 pixels inclusive. There are exactly nine one-tile levels left, including the one-pixel image. An original that already fits one tile needs separate handling. Its count is `1 + (max(width, height) - 1).bit_length()`.

For example, 513 by 513 and 768 by 768 both use nine tiles, then four, then nine single tiles, for 22 files. The batch dictionary stores that total once. It also stores the remaining count after up to two multi-tile levels, so different initial grids can share a smaller grid. Results stay in request order.

The dictionary starts fresh per call and stores at most two entries per input plus the single-tile tail. With no shared grids, misses still require counting the remaining levels. Dictionary work and temporary storage can outweigh reuse on small batches or unrelated sizes. Exact duplicates can also favor a simple cache of complete records.

Run `python3 -B -bb check.py` for hand calculations, an independent count using tile spans in original pixels, mixed ordering and duplicates, and two sets of 8,192 distinct dimensions.
