# Exact scalar sums over comparison trees

`Solve` collects equal products of column powers. Each exponent occupies one byte because a term has at most 48 factors. A comparison admitting every pair separates independent components. Summing a component replaces its powers with scalar coefficients, which can cancel before later scans.

Each edge assigns compact positions to distinct child keys. Equality reads one bucket. Exclusion subtracts that bucket from the total. Ordered comparisons sort keys once and use prefix sums with separate strict and inclusive boundaries.

For a fixed parent row, child choices are independent. Their sums multiply with fields from that same row. Unused branches supply counts, preserving duplicates. Each edge retains at most a count vector and one other vector.

Signed arithmetic promotes overflowing operations to fresh `big.Int` values. With D row and parent positions and T distributed terms, expected work is O(D log D + TD) at fixed expression limits. Storage uses O(D + T) cells. Sorting, repeated scans and large integer allocations can dominate.
