# Combining additive terms before a tree join

Expand the formula into signed monomials, packing each field exponent into six bits. At most 48 leaves can contribute to one exponent. Process children before parents.

For each local product, collect the polynomial multiplying it outside the subtree. Divide its coefficients by their signed greatest common divisor. Local products with identical normalized polynomials share one sum. For example, ax + by + bx + ay needs only the sum of a + b from the child containing a and b.

Each row combines its fields with child summaries aligned to that row. Siblings vary independently once the row is fixed. A missing factor uses the child count. This preserves correlations within rows, duplicates and groups whose signed totals vanish.

Equality uses buckets. Inequality uses a total minus a bucket or a sorted prefix with the appropriate strict or inclusive boundary. If every parent selects the same rows, substitute the sums directly and retain a separate count multiplier.

For N input rows, T expanded terms and L expression nodes, expected work is O(N log N + NT + LT log(T + 1)) with fixed table limits and unit-cost arithmetic. Storage is O(NT + LT). Distinct exterior factors can require many summary columns. Sorting can dominate small jobs, and large integer products cost more than this model charges.
