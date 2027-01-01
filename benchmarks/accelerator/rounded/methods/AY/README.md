# Cubic charges on rounded quantities

Remove the pure index terms and round the slope to its nearest integer. For negative remainders, use −floor(t/d) = floor((d−1−t)/d). Zero intercepts skip one translation.

Charge the residual staircase at its maximum height everywhere. For each level, subtract the incremental charge over the prefix that falls short. Its length is another floor with at most half the previous denominator. Sixfold scaling keeps all cubic transformations integral. Linear charges need only strip lengths.

The solver uses a fixed number of integers and logarithmically many reductions. It supports degrees through three. Larger operands increase arithmetic costs.
