# Summing rounded charges

The solver evaluates up to four records directly. It sums powers separately and uses a scalar floor sum when the only rounded term is linear.

For mixed prices, rounding the slope to the nearest integer at least halves the denominator after transposition. Reversing the residual slope requires complementing the intercept remainder to preserve ties. Start with the final stair height everywhere. Subtract each step’s price increment over all preceding positions. These corrections form another cubic in the step and its starting position. Sixfold scaling keeps coefficients integral. Reductions are logarithmic, with costs depending on integer size.
