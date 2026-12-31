# Summing nested affine ranges with integer power sums

Expand the expression into signed monomials. Four bits per variable encode its exponent, so adding keys multiplies monomials without carries. Remove leading singleton ranges by setting their indices to zero.

Eliminate remaining indices from inside out. For exponent p, summing over a range of length x gives a polynomial that vanishes at zero and increases by x to the power p when x advances by one. These properties uniquely determine the coefficients. Nonnegative bounds make this identity valid at every prefix, including empty ranges.

Constant stops use factored power sums. For stops of the form x, x+1 or x+2, shift the coefficients directly. Other affine stops use Horner’s rule. A common denominator of 2520 per symbolic sum keeps all coefficients integral until the final exact division.

Each elimination raises degree by at most one. With k indices remaining there are at most C(10,k) distinct monomials. Operation counts therefore depend on expression size, depth and degree. Dense products and large integers cost more. Setup can dominate tiny loops.
