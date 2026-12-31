# Summing dependent integer ranges with shared moments

The solver collects equal monomials, then removes loops from the inside out. For a constant stop each monomial factors into one power sum per independent axis. For a dependent stop B, the sum of jᵖ below B is the unique polynomial vanishing at zero whose forward difference is Bᵖ. Horner's rule combines contributions before multiplying by the affine stop. A common denominator per stage allows exact integer arithmetic.

For the last two loops, mixed moments of xⁱ(a + bx)ᵏ follow by distributing one factor of a + bx. The solver computes only the moments requested within that call.

Each elimination increases total degree by at most one. With r indices left there are at most 10 choose r monomials, at most 252 here. Work depends on occupied terms and integer widths. Coefficients use arbitrary precision. Nonnegative bounds permit an exact empty-range check. The method assumes the stated degree and dimension limits.
