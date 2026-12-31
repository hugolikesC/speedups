# Positive line-count gaps

Sum the right page’s line count minus the left’s whenever the right page is longer. Duplicate rows count separately. Swapping tables and negating both counts preserves each gap, allowing us to index the smaller table.

Scan directly for 64 pairs or fewer. For compact ranges, sweep a histogram. Raising the threshold by one adds one per count at or below the previous threshold. Wider ranges use sorted prefix sums. If k counts precede y, their contribution is k times y minus their sum. Equal columns verified by value allow a single histogram sweep or a weighted sum of sorted counts.

For N total rows and s on the smaller side, space is O(s). Time is O(N) for compact ranges and O(N log(s+1)) otherwise.

With B = 16,384 rows per side and magnitude L = 1,000,000, prefix sums and k times y have magnitude at most BL. Absolute rank terms sum to at most B²L. Gap calculations stay below B²(2L+1), under 2⁴⁹. Signed 64-bit arithmetic suffices.
