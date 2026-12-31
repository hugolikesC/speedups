# Summing nested ranges with exact power sums

The solver collects like terms in a sparse polynomial. Four bits hold each variable’s exponent. Adding packed keys multiplies monomials because total degree never exceeds ten.

Eliminate the last variable first. Its kth power sums to a polynomial in the stop of degree k + 1. The checks verify each numerator F and denominator m by proving F(0) = 0 and F(x + 1) − F(x) = m times x to the kth power, coefficient by coefficient. These identities cover every nonnegative stop, including empty ranges.

Horner’s rule substitutes an affine stop using only multiplication by linear factors. Each elimination raises total degree by at most one. A common denominator keeps intermediate coefficients integral. Stops equal to an earlier index plus one or two can add the extra endpoints directly. The last two loops often need no new polynomial.

At most 252 distinct monomials fit the degree and depth limits. Operation counts are independent of range lengths. Dense products, large integers and setup for tiny sums can still be costly.
