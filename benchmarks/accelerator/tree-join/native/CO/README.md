# Combining sibling summaries by key

Visit tables from last to first so every child finishes before its parent. For each outgoing key, add the number of matching choices and their summed weight products. Duplicate rows make separate contributions. A zero total with a positive count still represents a match.

Sibling subtrees are independent once the parent row is fixed. When siblings use the same parent column, intersect their keys and multiply counts and totals separately. If that column is also the outgoing key, the multiplier is constant across its group. Apply it after aggregation. At most two other columns need lookups per row.

A range scan selects arrays for spans up to twice the row count and hash maps otherwise. Dense intersections align overlapping slices. At 32,768 rows each array uses at most 2 MiB. Sparse roots require a final sort. Native arithmetic assumes intermediate counts and sums of absolute products stay within 2^120.
