# Grayscale preview of RGB tile palettes

A tile editor exports one text record per tile in the form `XX YY RRGGBB`. The first two hex bytes locate a tile on a 256 by 256 canvas. The last six hex digits give its color. The preview needs one grayscale byte per record, in the same order, so the editor can pair each result with its original tile.

For example, `0C 07 123456` locates tile (12, 7). Its red, green and blue codes are 18, 52 and 86. Their weighted sum is 77 times 18 plus 150 times 52 plus 29 times 86, or 11680. Dividing by 256 and rounding to the nearest integer gives **46**. Adding 128 before integer division rounds half steps up. This preview operates directly on RGB codes. It assumes opaque colors and applies no gamma correction.

## Repeated colors

The generator uses distinct coordinates in a strip of up to 32 rows. Each palette index selects a color by adding a fixed odd step to a seed-dependent starting color, modulo 2 to the power 24. An odd step visits every color before repeating. Cycling through the first k indices therefore gives exactly k distinct colors for a nonempty request.

The two stages separate the color text from its coordinates and convert that text to a gray level. A small palette lets a general mapper share the hex decoding and arithmetic across many different tiles.

## Bulk conversion

The handwritten version uses the fixed record format. Joining the records preserves byte boundaries, so one hex decode produces five bytes per tile. Every fifth byte starting at offsets 2, 3 and 4 gives the red, green and blue channels respectively.

Each channel is packed into a Python integer with one 16-bit digit per tile. Multiplying by a weight acts on all tiles together. Even the largest weighted sum with the rounding bias is only 256 times 255 plus 128, or 65408. It fits below 65536, so no carry can affect another tile. The high byte of each digit gives the rounded result. Explicit little-endian packing and a fixed output width preserve order and trailing black tiles.

This method needs linear temporary space for the joined text, decoded records and packed integers. Preparing the buffers may cost more than a direct loop on short batches. It processes every tile even when the palette is tiny. A variable-width coordinate field would require a different decoder.
