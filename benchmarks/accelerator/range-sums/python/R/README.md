# Exact sums over nested ranges

`solve(bounds, expr)` expands the expression into a sparse polynomial. Each index gets four bits in a monomial key. Multiplication adds keys without carries because no exponent exceeds ten.

The solver removes loops from the inside out. For a constant stop, equal lengths share sums of powers within the call. An unused independent index contributes its length as a multiplier. An unused dependent index still contributes its entire affine stop.

For exponent k, the power sum starts at zero and its first difference at n equals n raised to k. The checks verify this identity coefficient by coefficient. Substituting a nonnegative affine stop therefore covers empty ranges too. Small shifts of one index reuse the same coefficients. More general substitutions use Horner’s rule and integer numerators with a shared denominator.

Each elimination raises total degree by at most one. Work depends on expression size, degree and depth. Large integers cost more per operation, and expansion can outweigh tiny direct loops.

Run `python3 -IBS -bb check.py` for bounded enumeration and large closed-form checks.
