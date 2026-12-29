# Map pixel edits to a 216-color palette

A drawing editor imports pixel edits into an indexed image. Each record has four hexadecimal digits for a pixel address, one space and six hexadecimal digits for the desired RGB color. The importer returns one palette index per edit, in order, even if a pixel is edited twice. The caller retains the addresses.

The palette uses levels 0, 51, 102, 153, 204 and 255 on each channel. As the palette index increases, blue changes fastest, then green, then red. Rounding each channel independently to its nearest level minimizes squared RGB distance. The spacing is odd, so integer channels never tie.

For example, `2C7A 1A80E6` gives the printable byte key `b"1A80E6"`. Its channels 26, 128 and 230 round to 51, 153 and 255. Their level numbers 1, 3 and 5 give palette index `36 * 1 + 6 * 3 + 5 = 59`.

## Sharing and batch conversion

Different pixels can use the same paint. A lookup by the six color bytes can share the hex decoding and rounding for identical keys. The batch version decodes the entire list in one call, producing five bytes per edit. It builds one translation table for all channels, using six runs of 51 entries trimmed by 25 at each end. This maps a channel c to `(c + 25) // 51`.

Taking every fifth byte at offsets 2, 3 and 4 skips the addresses and separates the color channels. Each channel becomes one integer with one byte per edit. The largest possible weighted sum is 215, so multiplying by the palette weights and adding cannot carry into an adjacent byte. Converting back at the full channel length preserves leading zero indices.

This works even for distinct colors. Table construction and packing can outweigh the scalar calculation on short batches. The temporary buffers grow with the batch. The method assumes fixed-width fields, an independent decision per pixel and a regular RGB grid.

## Synthetic edits

Each drawing uses consecutive addresses. The starting address is at most 16383, leaving room for 8192 edits. A seed selects the starting color. An odd stride through the 24-bit color space visits all colors before repeating, so the first k entries are distinct. Cycling through those entries assigns exactly k color keys independently of the number of times each is used.
