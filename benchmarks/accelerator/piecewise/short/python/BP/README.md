# Skipping zero contributions on short runs

The solver carries the active indices through a valid cost tree for zero to sixteen positions. Addition, subtraction and constant scaling work directly on totals. A conditional with two fixed rates needs only a match count. Other conditions split indices by the exact sign of the quadratic, including ties.

When one branch of a factor is zero, the solver moves multiplication into the other branch. For computed zeros it can filter indices before visiting the second factor. Only products need individual values, which stay in index order.

These shortcuts rely on pure integer expressions. Dense products still allocate short sequences. Partitioning and merging can cost more than a scalar walk, especially when few factors vanish.
