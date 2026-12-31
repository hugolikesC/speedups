# Reusing comparison boundaries across polynomial terms

Expand the expression into signed monomials. Six bits per field suffice for its exponent because a 95-node expression has at most 48 leaves. Evaluate the constant one separately to count matches.

Each edge uses one plan for all terms. For ordered comparisons, sort the side with fewer distinct keys. With sorted parent keys, each child enters the running sum at the first parent accepting it. With sorted children, each parent requests a prefix. Scan downward for parent less than child and upward for greater than. The insertion side decides ties. Equality uses a bucket per child key. For `!=`, subtract the equal bucket from the total. Unconditional edges return a scalar.

For a fixed parent row, child choices are independent. Multiply their sums with that row’s fields before grouping. This preserves correlations and duplicates. Terms identical inside a subtree share a result until its last use. Only counts decide group existence.

For N rows, at most U distinct keys per join column, T terms including the count and G surviving groups, expected work after expansion is O(N log(U+1) + TN + G log(G+1)) with bounded arity. Storage can reach O(TN). Distinct projections can force repeated scans, large integers raise arithmetic costs and planning can dominate small jobs.
