# Exact sums over a tree of comparisons

Distribute the expression and combine products with identical field powers. Plan comparisons from the leaves upwards. Discard rows lacking a required match. A uniform key turns the edge into a local filter. Equality uses shared key groups. Exclusion subtracts the equal group from the total. For ordered comparisons, each child enters a cumulative sum at the first eligible sorted parent key.

Given a parent row, its child choices are independent. Multiply their sums by that row’s factors and add each physical row separately. A subtree available in full to every surviving parent contributes one independent factor. Consecutive products reuse unchanged subtree sums.

Bound absolute contributions using 20 bits per field occurrence and the product of retained row counts. Bounds through 2^62 allow signed 64-bit arithmetic. Larger sums and all coefficients use arbitrary precision.

Storage is linear in input rows for fixed tree size and integer width. Sorting, large products and up to 64 passes can dominate small queries.
