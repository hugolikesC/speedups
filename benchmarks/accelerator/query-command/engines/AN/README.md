# Exact sums over a tree of tables

Solve expands the expression into products, combines equal powers and removes zero coefficients. For each product, a parent row multiplies its own field values by one subtotal per child. Summing these contributions preserves duplicates and correlations without listing matching combinations.

Child rows share buckets by join key. Equality reads one bucket, inequality uses a prefix or suffix, and exclusion subtracts a bucket from the total. If every parent selects the same subset, that subtree becomes an independent factor. A change of powers invalidates only the affected tables and their ancestors.

Root grouping requires one observable field, multiple terms and evidence of repetition. Counts preserve physical multiplicity. A misleading sample can waste setup work.

With N input rows and T terms, planning takes expected O(N log(N+1)) work. Evaluation uses O(TN) arithmetic operations and O(N+T) storage slots. Signed overflow promotes individual results to arbitrary precision. Large products increase allocation and arithmetic costs.
