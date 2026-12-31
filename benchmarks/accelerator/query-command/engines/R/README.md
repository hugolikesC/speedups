# Exact totals from reusable join indexes

Solve distributes the expression into at most 64 signed products. Equality joins let both sides use the same field in a product. Collecting like products can then cancel entire terms before indexing.

Each parent field used for filtering gets one index shared by its children. Ordered comparisons use sorted distinct parent keys. Each child row contributes to one bucket or none. A cumulative scan gives every eligible parent its sum. Inequality by exclusion subtracts each matching bucket from the total.

For each product, visit children before parents. Multiply their sums with the fields of one physical parent row before adding across rows. This preserves correlations and duplicates. Independent components multiply at their roots. Each node keeps its last result for reuse when its subtree needs the same powers.

With fixed table and expression limits, planning takes expected O(N log N) time for N rows. Each product costs at most a linear scan. Large integers increase arithmetic and storage costs. Operations promote to big.Int before overflow.
