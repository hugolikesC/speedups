# Counting bytes for every pair of square crops

A comparison sheet puts the larger crop on the left and a smaller crop on the right. For outer radius i, all i sheets have height 2i+1. Their right columns have widths 1, 3 and so on through 2i−1. These odd numbers sum to i². Including the left squares and a gutter of g pixels on each sheet gives i(2i+1)(3i+1+g) pixels.

Expand this cubic and sum the first three powers of i over radii below n. Writing p = n(n−1), the result is p times the quantity 9p + (10+4g)n + g−2, divided by six. Multiplication by the packed bytes per pixel gives the exact storage total. Fewer than two radii yield zero.

The method uses a fixed number of integer operations. It assumes the supplied odd widths, strictly smaller inner radii and rectangular storage including blank pixels. Row alignment or scaling would change the calculation.
