# Combining scalar terms before reading parent rows

This adapts R's packed monomials and sparse comparison indexes. The scalar path drops output groups, label sorting and the unconditional count pass. One possible selection needs no index. Expand and cancel terms before reading whole columns. Stream fields used in one product and retain columns needed repeatedly.

Given a parent row, sibling choices are independent. Multiply their sums with factors from that same row. Equality uses matching slots, unequal keys use total minus matched mass and ordered comparisons use prefixes. A missing factor contributes its number of choices. Independent components supply only the moments still requested. A zero common multiplier ends the query.

At the root, terms identical outside one child can combine their signed child vectors before visiting parent rows. Distributivity permits one scan per distinct remainder. This runs when the selected branch has at most half as many slots as parent rows.

For N rows and T terms, expected indexing and aggregation cost O(N log N + TN) before integer bit costs. Wide keys limit reuse. Planning can dominate tiny inputs.
