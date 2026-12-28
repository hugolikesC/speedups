# Flattening translucent swatches for a CSS palette

A design tool needs opaque color labels for cards displayed on a white page. The low four bytes of each integer give straight alpha, red, green and blue in that order, with blue in the least significant byte. Any higher bits are ignored. The output is a lowercase seven-character string such as `#ffbf7f` for `0x80ff8000`.

The preview blends the stored channel values directly. It assumes a white background and unmultiplied colors. A color-managed preview that requires linear-light compositing would need a different rule.

## One swatch

For channel `c` and alpha `a`, the blend numerator is `x = a*c + (255-a)*255`. The scalar conversion rounds to the nearest byte using `(x + 127) // 255` and formats the three channels. Alpha zero gives white and alpha 255 leaves the color unchanged.

## One batch

For intermediate alpha values, `fast` works on three channels in a single integer. Multiplication by `1 + 2**24 + 2**48` repeats the low 24 bits of the inverted color three times. Keeping the bytes at bit offsets 0, 32 and 64 gives the distances from white for blue, green and red. Each 32-bit lane now holds one channel.

Within each lane the code computes `x + 128 = 255*255 + 128 - a*(255-c)`. The subtraction cannot borrow from another lane. Multiplication by 257 leaves the result below `2**24`, so the lanes stay separate. The byte at bits 16 through 23 gives the exact rounded channel.

To see why, write `x + 127 = 255q + r` with `0 <= r < 255`. Then

    (x + 128) * 257 = 65536q + 257(r + 1) - q

Since `0 <= q <= 255`, the remainder after the first term lies between 2 and 65535. Keeping the indicated byte therefore gives `q`. Repeating the three selected bytes at the same 24-bit spacing places blue, green and red at offsets 64, 72 and 80. A shift and mask give one RGB integer to format.

For eight or more swatches, two occurrence counts decide whether to group duplicates. If both sampled words repeat, a local dictionary converts each distinct word once and restores the full order. The probes can miss a repeated palette or trigger grouping for a mostly distinct batch. The extra scans, temporary storage and arithmetic on wider integers can outweigh the work saved. The direct path and the batch path both take linear work under ordinary dictionary hashing.

## Inputs and checks

The generator advances by an odd step modulo `2**32`. The step is coprime to the modulus, so each seed has a full cycle before any word repeats. An odd multiplier on the seed also gives distinct starting words throughout the supported seed range.

Run `python3 -B -bb check.py`. It checks explicit labels, mixed and reordered palettes, repeated colors, both 8192-word sets and every combination of one channel and alpha in each of the three lanes against an independent byte calculation.
