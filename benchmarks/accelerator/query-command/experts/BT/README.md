# Squared line-width differences for equal path lengths

Each ordered pair with equal path lengths contributes the squared difference
of its maximum line widths in bytes. Group the smaller layout by path length.
For a group with count n, width sum S and sum of squares Q, an opposite
width w contributes `Q + w(nw − 2S)`. Matching projected rows in identical
order allow the self-join formula `2(nQ − S²)` per group.

Compact key ranges use direct indexing. Wider ranges use a map. Expected
time is linear in the combined row count. Space is linear in the smaller
input size.

Widths have magnitude at most one million. A single opposite row and its
intermediates stay within 16,384 times four trillion. The self-join uses
signed 64-bit products through 2,048 rows since twice 2,048 squared times
one trillion fits. Larger groups use `math/big`. Nonnegative subtotals move
to an arbitrary-precision accumulator before addition could overflow.
