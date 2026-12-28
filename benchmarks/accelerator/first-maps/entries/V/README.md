# Studio cue previews on a compact color display

A lighting desk previews a cue fading in over a fixed blue standby wash. The input is one unsigned 32-bit word. Its four bytes, most significant first, hold the mix level and the cue's red, green and blue levels. Mix 0 displays the standby color (24, 48, 80). Mix 255 displays the cue alone. The preview interpolates console values directly, with no model of a particular lamp or display.

For each channel, the desk weights the cue by the mix and the standby level by 255 minus the mix. It divides the sum by 255 and rounds to the nearest integer. The screen needs an RGB565 pixel, so the desk keeps the top five red bits, six green bits and five blue bits, in that order. A black cue at mix 128 gives levels (12, 24, 40), which become (1, 6, 5) and produce pixel 0x08C5.

The sampler advances by an odd step modulo 2 to the power 32. That step is coprime to the modulus, so all 8192 settings are distinct. An odd multiplier also gives different starting words for different permitted seeds.

## Blending three channels together

The batch path makes three copies of the 24 color bits in one integer and masks out all but the blue, green and red bytes at offsets 0, 32 and 64. All three channels share the same mix. One multiplication by a scaled mix therefore handles the variable part of the blend. The fixed part is prepared once per batch.

For a channel with weighted sum t, the rounded value is the high byte of (t + 128) times 257 in a 24-bit word. To see why, write t as 255q + r with r between 0 and 254. The product equals 65536q + (r + 128) times 257 minus q. The extra term is nonnegative and crosses 65536 exactly when r reaches 128, since q is at most 255. Even the largest product fits in 24 bits. Although the color difference can be negative, the full expression is an exact sum of nonnegative channel products spaced 32 bits apart before any bits are discarded.

The final mask keeps bits 19 through 23, 50 through 55 and 83 through 87. Multiplication adds copies shifted by 53 and 27 bits. The blue bits move to 72 through 76, green to 77 through 82 and red stays at 83 through 87. Other copies lie above the result or end at bit 55, too far below to carry into bit 72.

## First-batch costs

Fewer than eight settings use the scalar operation. Otherwise a sample of up to 64 settings decides whether to group equal words. When at least one eighth of the sample repeats, the batch converts each distinct word once and expands by the original keys. Grouping is exact for any order. A misleading prefix can waste a dictionary or miss repetitions later. Large integer arithmetic and setup can also outweigh the operations saved on short batches. No palette survives a call.

The checks compare both implementations with independent channel calculations. They include boundary pixels, mixed and repeated settings, and every mix and single-channel level pair with varying neighboring channels.
