# Exact sums over a tree of tables

A constant or column over independent tables needs only table sizes and at most one column scan. For other queries with at most 16 possible row selections, the solver evaluates the expression directly.

Larger queries expand the expression into at most 64 signed products, fold singleton fields into coefficients and combine identical products. For each product, a row multiplies its own fields by the matching sums from each child. Summing these contributions preserves duplicate rows and correlations between fields. Consecutive products reuse unchanged subtree sums.

Each join indexes the smaller table once. Singletons need only a mask. Equality uses key buckets. For unequal keys the solver subtracts the matching bucket from the total. Ordered comparisons use sorted boundaries and prefix or suffix sums. Each edge needs space linear in its two input sizes.

Signed arithmetic widens to immutable big integers on overflow. A leaf sum of pairwise field products fits 64 bits because its magnitude cannot exceed 16,384 times a trillion. Distinct products can require repeated scans, and large intermediates cost allocations.
