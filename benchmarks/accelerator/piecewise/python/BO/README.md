# Summing costs across changes in rates

The solver splits each condition into integer intervals. Exchanging branches and negating the polynomial reduce the comparisons to equality or an upper bound of zero. For an integer value, adding one converts a strict negative test to an inclusive one.

With positive quadratic coefficient a, the inclusive test becomes (2ax + b)² ≤ b² − 4ac. An integer square root gives exact endpoints. Equality also requires a perfect square and divisible numerators. Advancing past each root handles a double root once.

Arithmetic combines coefficient tuples by merging the two ordered interval lists. A product uses convolution on each overlap. Equal neighbors merge. Prefix formulas through degree eight sum each piece exactly. Each formula vanishes at zero and its forward difference is the corresponding power.

Each comparison introduces at most four cuts. With m nodes and degree d, arithmetic work is O(m²(d + 1)²) in the worst case. Many isolated exceptions and large coefficients increase costs.
