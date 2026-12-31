# Grouped polynomial sums on a join tree

Expand the expression into a sparse polynomial. Substitute singleton values and follow equality keys toward the root. Both substitutions hold on every match. Each field needs six exponent bits because a formula contains at most 48 leaves.

Process children before parents. Each child supplies its count and selected sums for every parent row. A term uses the count for any child missing from that term. Products with proportional coefficients across all outside monomials share one weighted sum. Factor common inputs before multiplying columns from the same row. Only then aggregate over rows. This preserves correlations while exploiting the independence of sibling choices given their parent.

Index the smaller side of each comparison. Equality uses buckets. For `!=`, subtract the equal bucket from the total. Ordered comparisons use binary search with prefix or suffix sums. Unconditional edges need only totals. Fold constant results into coefficients, tracking count factors separately. Sort the root groups and keep positive counts even when signed sums vanish.

For N rows, L expression nodes and T distributed terms, expected work under the table limit is O(LT + T² + N(T + log(N+1))) with O(NT + T² + L) extra space, counting integer operations at unit cost. Distinct projections can require all T sums. Large powers make arithmetic costlier, and tiny inputs may favor direct enumeration.
