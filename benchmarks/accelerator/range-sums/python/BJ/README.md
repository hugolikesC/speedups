# Summing nested ranges in the ordinary monomial basis

The solver collects equal products in a sparse polynomial. Each exponent occupies four bits, so multiplying monomials adds their keys. Summing one variable increases total degree by at most one. The degree plus the number of remaining loops stays at most ten, preventing carries.

For exponent p the power sum F satisfies F(0) = 0 and F(t + 1) − F(t) = t raised to p. These identities justify the coefficient formulas at every nonnegative stop, including empty ranges. Constant stops use factored numeric formulas. Dependent stops use a shared integer denominator per level. One-variable stops with offsets zero through two admit direct shifts. For general affine stops, Horner substitution combines equal powers before multiplying by the bound. The final division is exact.

At most 252 monomials fit any level. Polynomial products can still visit every pair of terms. Operation counts depend on the expression and dimension, while integer widths depend on the bounds. Sparse expansion can cost more than a tiny direct loop.
