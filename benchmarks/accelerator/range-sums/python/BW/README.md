# Sharing power sums across a loop nest

The solver expands each distinct arithmetic subtree once per call and combines equal monomials. Four bits per position store its exponent. With k indices left, the degree is at most 10 minus k, so adding packed exponents cannot overflow a field.

Eliminate indices from the inside out. For power p, its prefix sum starts at zero and increases by the old endpoint raised to p. The checks verify this polynomial identity at enough points to prove it for every stop. Substitution of a nonnegative affine stop raises total degree by at most one.

Terms sharing an exponent reuse its translated coefficients. One dependency shifts exponents directly. For several dependencies, Horner's rule substitutes the common linear form into polynomial coefficients. A shared denominator keeps arithmetic integral. Independent multiplicities factor out, and a final quadratic in two indices uses six moments directly.

With k indices there are at most C(10,k) monomials per polynomial. Dense expansion, large integers and dictionary setup can still cost more than visiting a small grid.
