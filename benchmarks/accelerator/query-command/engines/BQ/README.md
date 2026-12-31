# Sharing row products across a filtered tree

Expand the expression into at most 64 signed products and merge identical field powers. For each product, fix a parent row. Its child subtrees now vary independently. Multiply their sums by the parent's field product before adding the row to its bucket. This preserves correlations within rows and counts duplicate rows separately.

Work upward, discarding rows with no surviving match. A common child selection becomes an independent scalar. Equality uses key buckets and inequality uses complements or cumulative sums. Narrow key ranges use cumulative presence counts. Sparse ordered keys require sorting and binary searches. Only requested cutoffs separate buckets.

Products sharing local powers and child results reuse a subtree sum. Each distinct calculation scans surviving rows once, with work per row for its factors and children. Many distinct selections and products increase temporary storage.

All arithmetic uses signed 64-bit values with bounds or overflow checks. An overflowing intermediate can require fallback even when later cancellation would leave a small answer.
