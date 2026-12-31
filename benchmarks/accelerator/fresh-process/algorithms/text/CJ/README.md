# Counting overlapping byte words

For a word of length m, valid starts run from l through r minus m, inclusive. Subtracting two prefix counts answers the request. The solver groups distinct requests by word and restores duplicates in input order.

For light workloads, bytes.count is safe when no nonempty proper prefix equals a suffix. Otherwise find advances one byte after a hit, preserving overlaps. Sparse starts support binary search.

The solver verifies a proposed period against the entire shifted input. Each start then matches exactly when its remainder modulo the period matches. Searching one period plus the next `m - 1` bytes covers the join.

When hits exceed a budget, intersecting shifted byte masks tests all candidate starts in parallel. Counts over blocks of 1024 bits support repeated queries. Storage is linear for the fixed byte alphabet. Many unrelated absent words can still require a separate scan apiece.
