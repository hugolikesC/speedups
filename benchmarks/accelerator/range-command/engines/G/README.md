# Summing nested loops with affine limits

Each monomial stores five exponents in four bits apiece. With m indices left the degree is at most 10 − m. Adding keys cannot carry between exponents. At most 252 distinct monomials fit. Known singleton indices become zeros before expansion.

Summing (x+1)^(p+1) − x^(p+1) from zero through b−1 gives b^(p+1). Expansion isolates the sum of x^p. Constant bounds use integer sums directly. For dependent bounds, summing a falling factorial of order k introduces a divisor of k+1. The least common multiple through p+1 clears these denominators. Horner’s rule shares multiplications by the affine bound. One exact division removes the accumulated scale.

With T terms per polynomial, expansion can require T² products per multiplication. Eliminating a variable takes at most ten affine multiplications with up to five terms each. Large coefficients increase arithmetic and allocation costs.
