# Sticker sheet yield with mixed rotations

A layout tool previews how many copies of one rectangular sticker fit in the 410 by 287 mm printable area of a sheet. Adjacent stickers need a 2 mm gap. Outside edges need no extra clearance. The cutter takes parallel bands across the sheet, either all rows or all columns. Stickers in one band share an orientation. Different bands may turn the design by 90 degrees. The result is the largest copy count under this cutting rule. Arbitrary two-dimensional nesting is outside the model.

An integer encodes width times 10,000 plus height, both in tenths of a millimetre. For example, 101 by 55.8 mm stickers fit four across and five down including gaps. Increasing the width to 101.1 mm reduces the best yield from 20 to 17.

The generator uses a million dimension pairs from 15.0 through 114.9 mm on each axis. A seed supplies a starting point and a stride ending in 7. That stride is coprime to one million, so all pairs are visited before any repeat.

## Searching the layouts

Adding a gap to each sticker dimension and to each sheet dimension accounts for exactly one fewer gap than stickers along a filled line. Call the resulting short and long sticker dimensions `w` and `h`. For each cutting direction, let `D` be the available depth. A tall band consumes `h` and holds `a` stickers. A short band consumes `w` and holds `b`.

For each possible number `r` of tall bands, `convert` fills the remaining depth with as many short bands as possible. The exact count is `r*a + b*floor((D - r*h)/w)`.

The batch method starts with the better of the two uniform grids. Any improvement needs both band types. Allowing a fractional final short band gives an upper bound on the count. After multiplying by `w`, that bound is

    b*D + r*(a*w - b*h)

Its slope determines which end of the mixed range to try first. The bound only decreases or stays level in that order. Once it falls below `(best + 1)*w`, no remaining integer count in that direction can improve the result. Equality still deserves a check.

The batch keeps one result per distinct input for the duration of the call. Repeats retain their original positions. Unique inputs pay for cache entries without later hits. When the two band types have nearly equal yields per unit depth, the bound can leave most layouts to check. The extra arithmetic can then outweigh the work saved.
