# Checked sums over tree joins

Try expands the expression into signed products, identifies columns linked by equality and combines like terms. Six bits per field hold every possible exponent because a valid tree has at most 48 leaves.

For each product, a row carries its own field factors multiplied by the sums from its children. Evaluating children first preserves correlations within a row. Duplicate rows contribute separately. Even tables absent from the formula supply multiplicity.

Each ordered edge sorts distinct parent thresholds once. A binary search assigns each matching child to the first accepting threshold. Prefix sums then answer all parents. Equality uses buckets. For `!=`, subtract the matching bucket from the total or sum accepted rows directly for a single parent key. Unfiltered edges use one total.

For N rows and T surviving products, the table work takes expected O(N log N + TN) time and linear space under the stated limits. All products reuse the indexes. Checked 64-bit arithmetic returns `(0, false)` on intermediate overflow even when later cancellation would yield a representable answer.
