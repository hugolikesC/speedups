# Summing nested ranges with affine stops

The solver collects the expression into a sparse polynomial. Each exponent occupies four bits, so multiplying monomials adds their keys without carries. Literal and variable factors go straight into the current term. A single monomial on independent ranges separates into a product of integer power sums.

Eliminate positions from the innermost outward. For a fixed stop, evaluate each required power sum once. For a dependent stop, substitute its affine expression into the power sum. One parent needs a shifted polynomial. Several parents share a Horner evaluation. The scaled polynomial for exponent e vanishes at zero and increases by 2520 times the current position raised to e. This proves the formula by induction for every permitted stop. Each scaled substitution contributes one factor of 2520 to the final exact divisor.

Summation raises total degree by at most one. With m variables left, at most 10 choose m monomials remain. Large stops increase integer widths. Polynomial setup can outweigh direct iteration on small loops. Negative stops would require handling empty ranges separately.
