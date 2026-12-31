# Summing nested ranges with one shared denominator

Expand the expression into monomials and sum out the innermost index first. Four bits per exponent suffice because each summation raises total degree by at most one. A constant singleton range replaces its index with zero. An unused independent range contributes its length.

For a nonconstant stop, the solver stores integer polynomials P for powers k through eight. Each satisfies P(0) = 0 and P(n + 1) − P(n) = 2520 n^k. The checks verify these identities coefficient by coefficient. Telescoping proves the scaled sum for every nonnegative stop, including zero. The solver tracks the shared divisor until the final sum. Constant stops use factored integer formulas through degree nine.

For stops x, x + 1 and x + 2, at most two extra summands extend the base formula. General affine stops use Horner’s rule after combining matching powers.

Work depends on expression size, depth and degree. Dense products can expand substantially, large integers cost more per operation and setup can outweigh direct iteration on tiny ranges.
