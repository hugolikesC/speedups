# Sharing subtree sums across polynomial terms

A term records each field’s exponent in six bits. An expression with 95 nodes has at most 48 leaves, so adding these packed keys multiplies monomials without carries. Equal keys combine their signed coefficients.

Keep only the exponents inside a subtree to identify what a parent needs from it. Terms with the same projection share one vector of sums indexed by parent row. The all-zero projection counts matching choices, even when their weights cancel. Single-use results stream through iterators. Shared vectors are released after their last consumer takes them.

Each row multiplies its own fields before combining child contributions. This preserves correlations. Once the row is fixed, sibling choices are independent, so their sums multiply. Children group by join value. Equality selects a bucket and inequality by exclusion subtracts it from the total. Ordered comparisons use sorted keys, binary searches and prefix or suffix sums. A free edge creates an independent component whose totals fold into coefficients before processing the root.

For N rows and T distributed terms plus the count, the bounded tree needs O(N log N + NT) expected operations after expansion and O(NT) auxiliary space. This assumes ordinary dictionary costs and counts integer operations. Many distinct projections increase storage, wide integers cost more, and planning can dominate small inputs.
