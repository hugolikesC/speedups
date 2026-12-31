# Summing nested ranges with integer power sums

The solver expands the expression into a dictionary of monomials, merging equal powers and dropping cancellations. Eliminating a loop raises total degree by at most one. The degree bound of ten therefore leaves room for each exponent in four bits.

For exponent r, the required power sum is the polynomial P with P(0) = 0 and P(t + 1) − P(t) = tʳ. Telescoping proves the formula for every nonnegative stop, including zero. The checks verify this difference coefficient by coefficient.

A fixed stop supplies a scalar for each exponent. With one earlier variable, the solver translates and scales the polynomial once per exponent. For several variables it collects coefficients by power of the stop and uses Horner’s rule. A shared denominator keeps every intermediate coefficient integral. Two remaining loops with a quadratic expression use six direct moment formulas.

Work depends on expression size, dimension and degree. Larger stops increase integer sizes. Dense polynomial expansion costs memory, and setup can outweigh direct iteration on small inputs.
