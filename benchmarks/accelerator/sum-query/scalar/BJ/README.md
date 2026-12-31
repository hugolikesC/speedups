# Scalar sums across independent join components

The grouped CR engine computes row counts first and aggregates results by root label. This version requests a count only where a product omits a subtree. The root sums weighted rows directly. Equal join fields share an exponent, singleton rows fix their values and matching products combine before any join scan.

An unrestricted edge separates independent components. The solver evaluates the smaller components first, folds their scalar sums into coefficients and combines products again. Within a component, a parent row fixes which child rows qualify. Multiplying the child sums by that row's local factors preserves correlations, duplicate choices and signs.

A single equality projection streams bucket lookups. Ordered joins can sort distinct parent thresholds and place each child at its first qualifying threshold. Otherwise they sort child rows and reuse prefix positions. Sampling affects only the choice of index.

Up to four recurring vectors survive per edge. More repeated projections can require recomputation. Skipping the count pass also loses early pruning when many rows have no completion.
