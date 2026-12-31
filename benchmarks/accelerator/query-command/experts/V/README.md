# Squared differences in incoming links

For each ordered pair from `traffic` and `traffic2` with equal directory IDs in field 0, sum the squared difference of field 3. Squaring makes the two sides interchangeable. Group the shorter table by directory, recording count n, sum S and sum of squares Q. Each value x on the other side contributes `Q + x*(n*x - 2*S)` for its directory. Duplicate rows count separately, even in self joins.

A compact key range uses an array. Wider ranges use a map, sharing a lookup across consecutive equal keys within each block. Expected time is linear in total rows. Storage is linear in the shorter table.

With n ≤ 16,384 and absolute values ≤ 10⁶, Q ≤ n·10¹² and the absolute product is at most 3n·10¹². These intermediates fit signed 64 bits. Each block covers at most 2,305,843 possible pairs worth at most 4·10¹² each. The block sum fits too. The solver combines blocks with `big.Int`.
