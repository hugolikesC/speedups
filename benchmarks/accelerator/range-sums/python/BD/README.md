# Summing nested ranges with power sums

The solver expands the expression into integer coefficients indexed by exponents. Four bits per exponent suffice because summing out one variable raises total degree by at most one. Multiplying monomials therefore adds their keys without carrying between fields.

For power p, the sum below n starts at zero and increases by n to the power p when n increases by one. These identities characterize each power sum on nonnegative integers, including empty ranges. Fixed stops use factored formulas through power nine.

For a dependent stop, the remaining depth limits p to eight. The table gives power sums scaled by 2520 to clear denominators. A single outer index plus zero, one or two uses direct substitution and any extra endpoints. For other stops, Horner’s rule combines terms before multiplying by the affine form. Each substitution preserves the scaled sum, so the final division is exact.

Arithmetic counts depend on expression size, degree and depth. Large integers cost more per operation. Dense products can fill 252 monomials, and expansion may cost more than short loops.
