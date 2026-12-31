# Squared line differences for matching heading counts

Group the smaller table by heading count. Each bucket stores count n, line sum S and sum of squares Q. A matching document of length x contributes Q + nx² − 2xS. Duplicates count separately.

For equally sized tables, compare corresponding heading counts and line counts while indexing. Each row contributes twice the sum of squared differences from earlier matches, counting both orders. A mismatch discards that subtotal and triggers a full probe of the completed index.

An array covers 128 adjacent labels. A map holds remaining keys. Expected time is linear in total rows. Storage grows with distinct keys on the smaller side.

With 16,384 rows and magnitudes through 10⁶, Q + nx² and |2xS| are each at most 3.2768 × 10¹⁶. One probe or a singleton scan contributes at most 6.5536 × 10¹⁶. Even twice this fits signed 64 bits. Subtotals move to arbitrary precision before an addition would overflow.
