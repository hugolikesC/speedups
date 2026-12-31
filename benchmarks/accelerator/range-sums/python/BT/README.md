# Eliminating nested ranges with power sums

The solver collects the expression into a sparse polynomial. Four bits per
index record the powers of one monomial. Multiplying monomials adds these
packed keys. The degree limit prevents carries.

For each exponent r, the stored polynomial S vanishes at zero and satisfies
`S(n+1) - S(n) = n**r`. The checks verify every coefficient of this identity.
Telescoping proves that S sums the powers below any nonnegative stop,
including zero.

Elimination proceeds from the innermost range outward. Fixed stops reuse
numeric sums. For a dependent stop, the solver groups coefficients by powers
of that stop and substitutes its affine expression using Horner's rule.
A common denominator keeps all coefficients integral. A stop one or two
positions past an index needs only the corresponding extra endpoint terms.
Two remaining ranges with an affine summand can be summed together.

Each elimination raises total degree by at most one. Depth and degree bound
the arithmetic count. Large integers still cost more, and preparing the
polynomial can outweigh a tiny loop.
