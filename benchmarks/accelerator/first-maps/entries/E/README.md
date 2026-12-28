# Centering museum images in gallery panels

A gallery viewer needs a placement rectangle for each photograph in catalogue
order. A row such as `0000000001-0001 6000x4000 480x320 6` describes the
image ID, stored pixel dimensions, panel dimensions and orientation tag.
The separate rendering step handles the rotation or reflection.

## Layout rule

Tags 1 through 4 preserve the stored axes. Tags 5 through 8 exchange them.
Fit the whole upright image without enlarging it. The limiting axis fills
the panel when shrinking. Round the other axis to the nearest whole pixel,
with half pixels rounded up and a minimum of one pixel. Center the image
with any odd spare pixel on the right or bottom.

The result is `widthxheight+left+top` in pixels. The example uses a
4000 by 6000 upright image. Fitting its height to 320 pixels gives a width of
213 pixels, leaving 133 on the left and 134 on the right. The returned value
is `213x320+133+0`.

Valid rows use printable ASCII and single spaces. IDs have ten decimal
digits, a hyphen and four digits. Both dimension pairs use a lowercase x
and positive values of one to five decimal digits without leading zeros.
The final tag is one digit. The generator assigns each batch a distinct
number and each image a sequence number from 1 through 8192. It mixes common
capture sizes with custom crops. All rows fit in 41 characters and all results
fit in 23.

## Sharing work within a batch

The ID identifies the photograph but has no effect on the rectangle.
`fast` takes the two dimension pairs as one substring. It looks up that
substring in one of two dictionaries according to whether the axes exchange.
Equal keys in the same dictionary guarantee the same upright dimensions and
panel. Only the first row for each combination needs conversion.

A full generated batch has 8192 distinct rows. The eight standard sizes,
five panel sizes and two orientation classes give at most 80 ordinary keys.
At most 1171 images have custom crops, one in every seven rows. Even if each
crop adds a new key, the batch needs at most 1251 calls to `convert`.

If the ends of a batch show duplicate complete rows, a separate dictionary
can also share the substring work. Its keys keep first occurrence order and
a final lookup restores every position. Sampling affects only this choice.
All storage is local to the call. Distinct crops can make most lookups miss,
and a few scattered duplicate rows can trigger unnecessary indexing.

Run `python3 -B -bb check.py` for hand calculations, an independent model
using exact fractions, all eight orientations, both full batches, reordered
rows and repeated records from mixed batches.
