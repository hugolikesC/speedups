# Contact sheet layout for rotated media

A media catalogue needs the placement of each preview in a 320 by 180 pixel cell. A synthetic manifest packs an asset number and a nine-digit geometry field into one decimal integer. The field contains one digit for clockwise quarter turns, four for the positive width and four for the positive height. The dimensions describe the source before rotation.

`prepare` exports those nine digits as ASCII bytes, preserving leading zeros. `finish` swaps the dimensions for odd turns and shrinks oversized frames to fit. It never enlarges a frame. It rounds to the nearest pixel with halves up, keeps each dimension at least one pixel and puts any odd spare pixel on the right or bottom. The resulting bytes specify width, height and offsets from the top left. The renderer handles the actual rotation.

For example, asset 7 with a 1920 by 1080 frame and one quarter turn has record `7119201080`. The field `119201080` describes a displayed frame of 1080 by 1920. Fitting its height to 180 gives a width of 101.25 pixels. The placement is `101x180+109+0`.

## Sharing work

Different assets can have identical geometry fields, so a pipeline can reuse the complete second stage even when every asset number is new. The generator assigns a distinct asset number to each position. It walks a grid of sizes and rotations with an odd stride modulo a power of two. Each residue selects one distinct grid entry before the cycle repeats.

The handwritten batch path skips exporting and reparsing the field. Taking the record modulo 200,000,000 keeps both dimensions and only the parity of the turn count. Half turns leave placement unchanged. A local dictionary stores the placement for each such key.

Even different aspect ratios can round to the same rectangle. Every resized frame fills the cell width or height. Two separate dictionaries reuse formatting for up to 180 heights at full width and 320 widths at full height. Smaller frames that already fit retain their original dimensions.

All tables start empty on each call. With ordinary dictionary costs, the batch uses linear work and one main entry per distinct geometry after dropping half turns, plus the output and bounded edge tables. Short batches or many distinct small frames can pay for lookups without much reuse. The checks compare both paths with exact rational scaling, including half-pixel cases at every edge size and all four rotations.
