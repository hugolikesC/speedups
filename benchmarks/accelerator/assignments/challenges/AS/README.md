# Ten targets sharing one input state

Five blocks assign ten fields at once. One pairs opposite fields and
stores each pair’s sum and difference in alternating target order. A
second computes two sets of prefix sums, then recovers eight inputs
by subtraction. Another replaces five fields with constants while the
other five still need their original values.

The limits case keeps coefficients at or below one million even when
intermediate products reach 10²⁴. The twelve-line case changes a common
reference before ten simultaneous updates. Its final field depends on
the original first two fields.

Three smaller blocks isolate subtraction of negative literals, a zero
multiplier and nested differences. The checker uses scalar arithmetic
on syntax trees. Zero and the standard basis determine every affine
row. Each block also gets 32 distinct signed test vectors.
