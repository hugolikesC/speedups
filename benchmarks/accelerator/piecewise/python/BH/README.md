# Summing changing rates with packed polynomial coefficients

The solver clips each conditional to the current integer interval. Strict inequalities shift the constant by one. Completing the square and using the integer square root gives exact endpoints. Equality requires an integral root. Arithmetic combines child intervals in order, splitting only at their boundaries.

On each interval the solver substitutes 2⁹⁶¹ for x. Ordinary integer arithmetic then computes the polynomial with its signed coefficients packed together. For L leaves the sum of absolute coefficients is below 2^(20L). Every leaf satisfies this bound. Addition and subtraction add the bounds at worst, and multiplication multiplies them. At most 48 leaves fit the grammar, so each coefficient is strictly smaller in magnitude than half the radix. Nearest-integer division recovers each digit exactly.

Power sums through degree eight give the interval total. With N nodes and K conditions, at most 4K+1 spans give O(N(K+1)) arithmetic work. Wide products and many overlapping tests can make short jobs expensive.
