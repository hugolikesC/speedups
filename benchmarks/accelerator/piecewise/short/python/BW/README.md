# Pruning short pricing intervals

The solver accepts valid integer trees over zero to sixteen indices. It normalizes strict comparisons by shifting the constant term by one. On nonnegative indices, matching signs of the quadratic and linear coefficients imply monotonicity. Otherwise the integer nearest the vertex and the two endpoints suffice to bound the quadratic. Equal endpoint answers alone can hide an interior root.

A decisive bound selects one branch for the whole interval. A crossing linear inequality splits by integer division. Other uncertain tests use first differences to find runs of identical answers. Addition and constant scaling operate on totals. Products of varying factors require aligned values, so they still incur per-index arithmetic and may allocate short lists at branch changes.
