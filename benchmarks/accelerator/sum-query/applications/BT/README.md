# Checking parcels before dispatch

A depot needs a second worker to verify each packed batch. The planner compares alternative delivery appointments, batches and available checkers. Each appointment records opening and closing minutes from shift start, route minutes and the latest departure in seconds. Subtracting the route time from the closing time gives that cutoff.

Packing must finish by departure. The checker must differ from the original packer. Verification takes a setup time, a charge in seconds per carton and extra seconds for each fragile carton. More experienced workers tend to check faster.

The result sums the seconds left after verification across all eligible choices. A negative contribution means packing fits but verification would delay departure. Positive margins can conceal those delays. The alternatives assume packing starts immediately and allow waiting before delivery. They do not allocate staff or reserve vehicles.
