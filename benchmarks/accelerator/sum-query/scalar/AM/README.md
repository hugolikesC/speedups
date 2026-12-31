# Scalar sums with independent component elimination

The grouped BU engine computes root labels, counts and totals. This scalar version skips label sorting and requests a subtree count only when a surviving term omits its fields. It evaluates arithmetic confined to one row together, preserving correlations and avoiding distribution of local sums. Equality permits substituting the matching parent field. Only expressions spanning tables need polynomial expansion.

A fixed row turns its incident comparison into a filter. Unconditional edges separate independent components. Summing one component replaces each distinct local product with a scalar. Equal remaining terms then combine or cancel before further work.

Within each component, child choices are independent given their parent row. Equality uses sums by key, exclusion subtracts from the total, and ordered comparisons use prefix sums at exact boundaries. A zero contribution kills only its own product.

For N rows and T surviving terms, fixed formula limits give expected work O(N log N + NT) after expansion. Cached projections can use O(NT) space. Repeated thresholds, wide formulas and large integers can raise costs.
