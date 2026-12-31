# Checked sums over comparison trees

Try expands the expression into at most 64 signed products. Columns linked by equality share one name, so opposite terms can cancel before any index is built. Each product runs from children to parents. A row multiplies its own fields by the compatible sums from its children. Summing these contributions counts duplicate rows separately.

Equality uses a hash table of shared keys. For `!=`, each parent receives the total minus the bucket with its key. Ordered comparisons sort the smaller side and assign compact ranks to both sides. Prefix sums then answer every parent lookup. Unrestricted edges split independent components. Adjacent terms reuse results for unchanged subtrees.

For an edge with N combined rows and M rows on the smaller side, ordered setup costs O(N log(M + 1)) and storage is linear. Each term scans the affected rows with bounded expression size. Arithmetic uses signed 64-bit integers. An overflowing intermediate can require exact fallback even when the final sum fits.
