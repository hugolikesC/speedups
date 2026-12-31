# Sharing column products across tree joins

Walk from leaves to root. Each surviving child key supports a complete subtree. Remove a parent row if any required child has no match. Equalities use key buckets. For a different key, subtract the matching bucket from the whole. Ordered comparisons use sorted keys and a binary search per parent row. A parent smaller than its child needs a suffix starting after ties. Allowing equality starts that suffix before ties.

Expand the expression into signed products. Sort field references within each product, retaining repetitions, and combine identical products. For each table, multiply its fields within the same physical row. Cache that vector when several distinct subtree calculations need it. Terms with identical local fields and identical child projections share a single result per block.

Fixing a parent row makes its child choices independent. Multiplying their conditional sums therefore counts every combination with its proper contribution. The empty product gives counts, so cancellations retain valid groups. Unconstrained edges separate independent components whose totals multiply.

For N input rows and T collected terms, the fixed schema limits give expected O(N log N + (T + 1) N) operations after expansion. Blocks of B terms use O((B + 1) N) working entries. Distinct products reduce reuse. Large integers increase arithmetic and storage costs.
