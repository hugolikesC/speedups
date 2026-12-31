# Summing one loop variable at a time

Expand the expression into a sparse polynomial. Four bits per exponent suffice because summing out a variable increases total degree by at most one and the final degree cannot exceed ten. Equal terms combine before each reduction.

For an inner index raised to power p, substitute the polynomial Sₚ of its range stop. This polynomial starts at zero and its forward difference at j equals j raised to power p. Telescoping proves the substitution for every nonnegative stop, including empty ranges.

Fixed stops allow immediate evaluation. For general affine stops, group coefficients by powers of the stop and substitute it once using Horner’s rule. A common denominator keeps intermediate coefficients integral. When the final inner stop equals the outer index plus zero, one or two, the solver combines both sums directly.

Each reduced polynomial has at most 252 distinct monomials. Work depends on expression size, depth and degree. Large integers increase arithmetic cost. Expansion and grouping may cost more than visiting a few points directly.
