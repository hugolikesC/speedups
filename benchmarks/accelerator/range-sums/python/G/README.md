# Summing nested ranges with Newton polynomials

The solver expands the expression into signed monomials and eliminates the innermost position first. Four bits per exponent suffice because each summation increases total degree by at most one, with a final limit of ten. Constant stops use exact sums of powers.

For a dependent stop N, synthetic division at successive integers converts powers of t into falling factorials. Write Fₖ(t) for the product of k consecutive integers descending from t. The difference Fₖ₊₁(t+1) − Fₖ₊₁(t) equals (k+1)Fₖ(t). Summing over the range therefore gives Fₖ₊₁(N)/(k+1), including zero for empty ranges. Nested multiplication substitutes the affine stop. A common denominator keeps intermediate coefficients integral.

Nonnegative slopes let the solver find the largest feasible positions by taking the last index at each level. Terms that vanish throughout those ranges can be dropped.

Expression size, degree and depth bound the arithmetic count. Large stops increase integer widths. Expanding products can create many monomials, and direct loops may cost less on tiny inputs.

Run `python3 -IBS -bb check.py` for exhaustive comparisons and analytical checks.
