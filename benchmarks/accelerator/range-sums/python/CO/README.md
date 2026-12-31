# Sharing power sums across nested ranges

The solver expands the expression into a sparse polynomial. Each exponent occupies four bits. Multiplication adds the packed keys without carries because every exponent stays below ten. Eliminating an index raises the total degree by at most one, so a polynomial with d remaining indices has at most C(10,d) terms, at most 252.

Stirling numbers express powers as falling factorials. Summing a falling factorial of order j below a nonnegative stop t gives the falling factorial of t of order j+1 divided by j+1. This follows by telescoping consecutive values and includes empty ranges. The solver groups matching orders, multiplies by shared affine factors in nested form and carries a common denominator until the final division.

For the last two indices, multiplying by a linear factor combines adjacent outer power sums. This avoids constructing another polynomial. Independent ranges use separate power sums.

Operation counts depend on expression size, depth and degree. Larger integers still cost more. Tiny loops may finish before symbolic expansion would pay for itself.
