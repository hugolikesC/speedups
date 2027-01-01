# Summing rounded charges by horizontal strips

Subtract the charge at zero height, then express each remaining charge as a sum of unit increments. Reversing the sum handles negative heights. A cubic charge gives a quadratic increment with six weights.

After floor division extracts a linear trend, sum each column to the maximum residual height. The missing part of each horizontal strip is a prefix. Swapping the axes of these prefixes transforms the six weights and reduces the denominator by a Euclidean step.

Wide denominators get one common factor check. Reduction takes logarithmically many steps with constant integer storage. Larger coefficients still increase arithmetic cost.
