# Which table owns the label?

With one table, each row contributes once. An empty table produces no groups. Duplicate rows count separately, and weights that cancel still leave a group.

Reversing the two tables and their join columns preserves nine matching pairs with total weight ten. Taking labels from the new root changes three groups into two. Swapping only the column numbers in another case creates two false matches. When a table plays both roles, a row can match itself.

In `at_bound`, multiplying table sizes and peak absolute weights gives exactly 2⁵⁵. The four matched products sum to an odd integer that double precision cannot represent exactly.
