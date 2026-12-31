# Checked sums over a tree of joins

An upward pass removes rows lacking a completion below them. A downward pass keeps only rows reachable from surviving parents. An edge accepting every remaining pair becomes an independent factor.

The engine groups equal parent keys once. For ordered comparisons it sorts these keys and assigns each child row to its first eligible group. A cumulative scan then serves every parent. For inequality by exclusion, prefix and suffix sums can recover individual complements when a grand total overflows.

Each product combines fields of one physical row before multiplying the sums of its child choices. Siblings are independent given that row. Repeated products within a subtree share a vector. An unused leaf contributes its multiplicity.

For N rows and T terms, expected work after expansion is O(N log N + NT + T²) with O(NT) storage under the fixed tree limits. Signed arithmetic is checked unless the input limits prove it safe. An intermediate overflow can require a wider retry even when the final result fits.
