# Short sums with direct comparisons

For two to sixteen indices, walk the tree once with the active indices at each node. A short loop tests each quadratic directly using integers. Strict inequalities shift the inclusive bound by one. Conditional branches receive only their selected indices.

Addition, subtraction and constant multiplication can operate on totals. A product of varying factors needs corresponding values, so its children supply ordered values to a lazy multiplication loop. Mixed branches restore index order before that loop. A single index needs only the constant coefficient of each condition. An empty range costs no traversal.

This assumes validated trees. Branch flags and temporary lists cost space, and testing each active index becomes expensive on long ranges.
