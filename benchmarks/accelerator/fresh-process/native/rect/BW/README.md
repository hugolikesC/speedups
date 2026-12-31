# Weighted window scans with unsigned offsets

Each request checks for an empty position window or an empty or reversed
key interval before visiting any rows. One pass over the selected slice
then computes both the count and the weight sum.

For ordered bounds, the interval width fits in an unsigned 32-bit integer.
Wrapping subtraction gives the unsigned distance from the lower bound.
For a key at or above that bound, the distance is below the width exactly
when the key is below the upper bound. For smaller keys, wrapping adds
2^32, putting them beyond every possible signed upper bound.

The comparison contributes zero or one to the count. Negating that bit
gives a mask that clears or preserves the weight before widening it to
64 bits. No index is built. Extra space is constant apart from the output.
Overlapping or repeated windows pay for every scan.
