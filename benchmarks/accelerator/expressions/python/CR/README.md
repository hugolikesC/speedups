# Reusing join positions across polynomial terms

Each product has a packed exponent key. Six bits per column suffice because an expression has at most 48 leaves. Adding keys multiplies monomials without carries. Coefficients remain exact Python integers. Equal join fields share a variable, so equivalent terms can cancel before weighted evaluation.

Each edge maps parent rows to child aggregates. Equality uses hash buckets. Inequality by exclusion subtracts a bucket from the total. Ordered comparisons use binary searches in sorted child keys, reversing the row order for suffixes. Unrestricted edges return one scalar. These positions serve every term.

For a fixed row, child choices are independent. Multiplying their sums by the local product preserves correlations within each row. Summing over matching rows therefore gives the subtree contribution. The empty monomial counts choices. If at least half a table has zero completions, compact the rows and remap positions. A zero weighted sum alone never removes a group.

Let H count input rows plus parent rows once per edge, M the largest table, S expression size and K distributed terms before collection. Expected work is O(SK + H log(M + 1) + KH) with unit-cost arithmetic. Eight-term blocks bound storage to O(SK + 8H). Blocks can repeat projections. Small inputs may lose to planning overhead, and wide integers increase arithmetic costs.
