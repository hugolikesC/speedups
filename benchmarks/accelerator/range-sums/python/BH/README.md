# Summing nested ranges by eliminating one index at a time

Literals and single indices in one or two loops use direct formulas. When the final two loops have a quadratic body, six monomial sums suffice. More general expressions use a dictionary of integer coefficients. Four bits per variable hold its exponent. Adding keys multiplies monomials because the degree bound prevents carries.

For each inner power, use a polynomial whose value at zero is zero and whose forward difference at n is 2520 times that power of n. Telescoping proves the formula for every nonnegative stop, including empty ranges. The checks verify these coefficient identities. Substitute the affine stop using Horner’s rule and track the common scale for exact division. Fixed stops and ranges ending at an outer index have simpler paths.

Eliminating a loop increases degree by at most one. Each polynomial has at most 252 distinct monomials. Operation counts depend on expression size, depth and degree. Dense products and large integers cost more, and setup can dominate a tiny literal loop.
