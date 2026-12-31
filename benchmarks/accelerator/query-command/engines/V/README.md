# Exact sums from row products

The solver expands each expression into at most 64 monomials, combines matching powers and removes zero coefficients. For each remaining term it multiplies fields from the same physical row by the qualifying sums from each child. Duplicate rows contribute separately. A subtree with no referenced fields supplies a count. Unconditional edges split the tree into independent factors.

Each comparison indexes the smaller table once. Equality uses buckets. For `!=` the solver subtracts the matching bucket from the total. Ordered comparisons use sorted keys and prefix sums. Each subtree caches its count and most recent nonconstant result.

Row counts and factor magnitudes bound partial sums. When necessary, scanning fields and completed buckets can tighten those bounds enough for signed 64-bit arithmetic. Wider calculations, coefficients and final sums use arbitrary precision.

For fixed expression and tree limits, storage is linear in input rows. Ordered indexing can take O(N log N) time for N rows. Each term needs at most linear work. Large powers and frequent cache replacements increase costs.
