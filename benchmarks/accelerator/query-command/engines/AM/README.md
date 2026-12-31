# Exact sums over a tree of table comparisons

Expand the expression into at most 64 products and combine equal powers. For each product, visit children before parents. A physical row multiplies its own field factors by one sum from each child. The subtrees are independent once that row is fixed. Duplicate rows contribute separately, including rows with no referenced fields.

Build lookup positions once. Compact keys use direct indexing. Sparse equality uses a dictionary. Sparse range comparisons sort distinct keys and locate prefix endpoints by binary search. The `!=` operator subtracts the matching group from the total. Wildcards separate independent components.

Absolute bounds on row counts and field magnitudes permit signed 64-bit operations. When needed, refine the bounds using the largest equality group. Larger products, coefficients and the final sum use arbitrary precision.

Two-table joins have specialized 64-bit dot products. For fixed expressions, work after indexing is linear in rows and groups. Unchanged subtrees reuse sums. Setup and conservative bounds can make small or selective queries expensive.
