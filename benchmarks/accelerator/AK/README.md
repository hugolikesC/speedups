# Shade selection in an isometric terrain editor

The editor redraws three views of a height map. Each frame requests shades for a pinned reference patch, the working canvas and a magnified brush footprint, in that order. The same tile can be visible in all three views. Every occurrence needs its own output position. The views share a fixed light and palette, so all changing inputs fit in the tile requests themselves.

## Requests and edits

Each tile is a square with side length eight height units. Its four unsigned corner heights occupy the low four bytes of an integer, starting with the least significant byte and proceeding northwest, northeast, southeast, southwest. Adjacent tiles share vertices. A tapered brush raises or lowers a small diamond of vertices by one to three units, clipping to the byte range.

Both sessions use synthetic terrain interpolated from a coarse grid of heights. Each view lists tiles in row order. The reference covers 8 by 6 tiles, the canvas covers 14 by 10 and the brush inset covers either 4 by 4 or 6 by 6.

* The ordinary session makes four strokes of seven steps on a gently graded map. The reference stays frozen. The canvas pans slowly, and the inset follows the brush on each step.
* The adverse session inspects a rougher height map one page at a time. Each of six vertical strips starts with a new frozen reference. Four successive edits visit separate pages of the strip. The inset still overlaps the canvas, but fewer previous requests describe the new ground.

## Exact shade rule

The two horizontal components of a tile's surface normal come from averaging the slopes of opposite edges. With a common scale factor the upward component is 16. The light vector is (1, 1, 2). The score is the floor of 256 times the nonnegative cosine between those vectors. The second stage divides by 16, rounds down and caps the result at shade 15. Thus a flat tile scores 209 and uses shade 13. A tile aligned with the light scores 256 and uses shade 15.

The specialist caches the final shade for each complete tile word within the current session. For a new word, let a be northwest minus southeast and b be northeast minus southwest. The normal is (a − b, a + b, 16), so its dot product with the light is 2(a + 16). If that is nonpositive, shade zero follows immediately. Otherwise the squared cosine is

```text
(a + 16)² / (3(a² + b² + 128)).
```

Only a and the absolute value of b matter. Raising every corner equally or exchanging the northeast and southwest heights preserves the result. For example, heights (8, 0, 0, 0) and (28, 20, 20, 20) both give shade 15. The specialist stores a computed shade in a byte table indexed by those two differences. The 271 possible lit values of a and 256 magnitudes of b require 69376 bytes. An unused slot holds 255, outside the palette.

For nonnegative c, flooring 256c and then taking the integer quotient by 16 gives exactly the floor of 16c. The specialist therefore multiplies the squared cosine by 256 and takes the integer square root of its integer quotient before saturation. Discarding the fractional part inside the square root cannot cross an integer square. This avoids floating-point decisions on palette boundaries.

## Reuse and limits

A runtime can cache the composition of two pure stages by full item whenever only the final value is observed. Applying that cached function in request order preserves repeats and requires no future frames. A smaller key needs a proof that equal keys force equal outputs. Here the light direction justifies discarding the sign of b. Changing the light, exposing other channels or sampling neighboring geometry would require revisiting that proof.

Setup includes the byte table and an empty cache. The cache grows with distinct tile words, and each frame still requires a complete result tuple. On short sessions with little repetition, lookup and initialization may outweigh saved arithmetic. The model gives one shade per tile and omits shadows cast by other tiles.

Run `check.py` with Python 3.10 or later. It compares complete replies with fresh scoring, checks shorter and reversed sessions, and verifies hand-computed shades, mirrored slopes and extreme corner values.
