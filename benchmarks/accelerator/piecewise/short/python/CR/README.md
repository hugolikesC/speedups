# Scalar evaluation for short cost schedules

For zero indices the answer is zero. A single index needs only one traversal. On longer inputs, linearity lets the solver add or subtract totals and apply constant factors once. It uses closed sums for constants, indices and squared indices.

Other products and conditional expressions run directly at each index. The evaluator handles leaves inside their parent, follows consecutive decisions in one frame and skips the second factor after a zero. These shortcuts rely on valid, pure integer expressions.

The solver builds no polynomial tables, partitions or lists of values. Recursive calls and integer operations still cost work. A product with many varying factors can revisit almost the entire tree sixteen times. Longer schedules are outside this comparison.
