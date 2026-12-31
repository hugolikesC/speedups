# Sharing affine bounds across power sums

The solver expands the expression into a sparse polynomial and removes the innermost index first. Each power sum vanishes at zero and its forward difference equals the corresponding monomial. These identities prove the table by telescoping. Constant stops reuse evaluated sums within a call.

For an affine stop, the solver combines all contributions to each power of that stop. One Horner evaluation substitutes the affine form. A shared denominator per elimination keeps coefficients integral until the final exact division.

Each elimination raises degree by at most one. With r remaining indices, at most 10 choose r monomials fit. Four bits per exponent suffice. A scaled table weight has magnitude at most 60 × 2520. The denominator product cannot exceed 2520⁴ because the outer stop is constant. Both fit in int64. Polynomial coefficients use arbitrary precision.

Expression products pair terms. Each Horner step multiplies each term by at most five bound components. Dense expansion and large integers can dominate small jobs.
