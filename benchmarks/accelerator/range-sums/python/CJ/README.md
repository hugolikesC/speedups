# Summing a polynomial over nested ranges

Expand the expression once and combine matching monomials. Four bits per variable hold its exponent. Adding packed keys multiplies monomials without carries because total degree never exceeds ten.

Eliminate indices from the inside out. For an exponent p, replace its power by the sum of pth powers below the stop. These polynomials vanish at zero and have forward difference n to the power p. The checks verify that identity on enough integers to establish it for each degree. A common factor of 2520 clears denominators. Integer division restores the exact total.

Fixed stops use numeric power sums. A stop with one variable reuses shifted coefficients within the call. For several variables, collect like powers of the stop and substitute the affine form by Horner’s rule. All stops are nonnegative, including empty ranges.

Each elimination increases total degree by at most one. Arithmetic work therefore depends on the expression size, degree and nesting depth. Dense expansions cost more, as do wider integers. Setup can dominate tiny loops.
