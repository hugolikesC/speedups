# Sharing paths between workflow requests

Walk up to 16 steps directly, stopping at the first repeated state. Sparse batches may raise this limit to 256 when even comparing every pair of positions across each walk costs at most n comparisons overall. A bit mask filters possible repeats. Only equal state IDs establish a cycle.

Group longer requests by start. Mark each unseen successor until the walk meets itself or a recorded path. Only the incoming branch needs reverse links. Each cycle supplies prefix sums and forms the base of a stack for traversing its incoming trees.

Before reaching the cycle, subtract two stack distances to get the departure total. Otherwise add the entry phase to the remaining steps. Division by cycle length gives the number of wraps. The remainder selects the endpoint.

Simple paths cost at most 2 × 10¹¹ in magnitude. Machine products are limited to 9 × 10¹⁸, leaving room for prefix differences. Larger products use independent big integers.

Worst-case work and storage are O(n + q). One long request can still require graph-sized storage.
