# Summing costs between changes of rate

The solver represents a cost by polynomial coefficients on consecutive
integer intervals. It visits each conditional branch only where that
branch applies. Addition, subtraction and multiplication merge the two
sorted lists of endpoints and combine coefficients on each overlap.

After orienting a quadratic P to have positive leading coefficient a,
completing the square gives 4aP(x) = (2ax + b)² − D. For P(x) ≤ 0 the
square cannot exceed D. Strict negativity lowers the limit by one.
Integer square roots and floor division give inclusive endpoints.
Equality also requires a perfect square and integral roots. Linear
tests need only division.

Each polynomial total is the difference of two sums of powers through
degree eight. With V nodes, degree d and K distinct cuts, coefficient
work is O(V(K+1)(d+1)²). Each condition contributes at most four cuts.
Overlapping tests can force repeated merges. On short ranges the
coefficient work can exceed a literal scan. Large coefficients also
increase the cost of exact integer arithmetic.
