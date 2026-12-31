# Grouping rows by their join results

The solver expands the formula into signed products and combines terms with identical exponents. It indexes the smaller table for each comparison. Equality uses numbered keys. For `!=` the solver subtracts the equal bucket from the total. Ordered comparisons use sorted keys and prefix sums. Unrestricted edges separate independent trees.

Each row records its incoming bucket and its lookup positions for every child. Rows with identical positions have the same neighbours. The solver multiplies fields within each physical row before summing these products by group. Each group then multiplies its sum by the child totals. This preserves correlations and duplicates because sibling selections are independent given the parent row.

A local sum of products of two fields has magnitude at most 16,384 × 10¹². Larger calculations promote to arbitrary precision before overflow.

For N rows and T terms, expected work is O(N log N + TN) at fixed expression limits. Storage is linear in N. Unique keys and wide integers can raise costs.
