# Pruning tree joins before checked summation

A backward pass removes parent rows that lack a matching child in any branch. A forward pass then discards children unreachable from the surviving parents. These tests suffice because each child has exactly one parent. Empty joins return zero before row arithmetic.

The solver distributes the expression into signed products and combines like terms. For each product, one row contributes its local factors times the matching subtotals of its children. Duplicate rows contribute separately. Unchanged subtrees reuse their previous subtotals.

Equality uses key buckets. Ordered comparisons sort distinct parent thresholds and assign each child to its first accepting threshold. Prefix sums then answer every parent. Exclusions use checked subtraction, with separate prefix and suffix sums if the grand total overflows.

With fixed schema limits, planning takes expected O(N log N) time for N rows and storage is linear. Each term takes linear work. Checked arithmetic may decline an intermediate overflow even when later cancellation would produce a representable answer.
