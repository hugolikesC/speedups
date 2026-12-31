# Exact loop sums with one shared denominator

Expand the expression into a sparse polynomial. Each key packs one exponent per four bits. Multiplying monomials adds their keys safely because total degree stays at most ten.

Eliminate counters from the inside out. For a counter raised to power p, substitute its power sum up to the exclusive stop. The coefficient table goes through power nine. The checks prove each row by its zero constant and its forward difference. That difference has degree at most p, so agreement with the desired power at p + 1 distinct points suffices.

Each elimination raises degree by at most one. Nonnegative stops keep the formulas valid even at zero. Constant stops use integer sums. A stop equal to an outer counter or its successor permits direct exponent shifts. General affine stops use one shared Horner evaluation. All coefficients share a denominator updated once per dependent loop.

At most 252 monomials fit. Work depends on degree and dimension, with pairwise products during expansion. Large integers increase arithmetic cost. Planning can dominate tiny jobs.
