# Converting named palette swatches to packed BGR colors

A drawing program imports a palette of named swatches. Each row starts with a hash sign, six hexadecimal RGB digits and a space. The rest names the swatch. Several swatches can use the same paint, and the program needs one packed color per row in the original order. Its paint interface stores red in the low byte, green in the middle and blue in the high byte.

For example, `#123456 Index` gives the ordinary RGB integer `0x123456`. The red channel is `0x12`, green is `0x34` and blue is `0x56`. Swapping the outer bytes yields the paint code `0x563412`.

The direct path parses the six digits with base 16 and then shifts and masks the channels. A cache keyed by the parsed color could reuse that second step across distinct names and different letter cases. The step is short, so hashing and maintaining a cache can outweigh the work saved.

The handwritten path combines parsing and packing. It extracts the digits, decodes each pair to one byte and reads the three bytes as a little-endian unsigned integer. That gives the first byte weight 1, the second 256 and the last 65536, exactly the required channel positions on any host. Built-in maps process one row at a time as the output tuple is built. No lookup table or other state persists across jobs.

This shortcut assumes valid fixed-width RGB entries without an alpha channel. It decodes even repeated colors, so heavy repetition can favor reusing results. For very short lists, building the maps and slice getter can cost more than direct calls.

The synthetic sheets give each swatch a different position number. The chosen palette size determines when the sequence of colors starts again. Within the palette, each step adds an odd increment modulo 2^24. The increment is coprime to the modulus, so the first 8192 positions of the unrepeated sequence all have distinct colors.
