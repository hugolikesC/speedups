# Grouped tree joins by ordered merging

Process tables from the last child back to the root. Each subtree returns
one sorted entry per matching parent key. The entry holds a count and a
signed weight sum. For a fixed parent row the child choices are independent,
so their counts multiply. Distributing the products of weights over those
choices also multiplies their sums. Adding contributions from duplicate
parent rows preserves multiplicity even when weights cancel.

Children using the same column share one intersection. A factor keyed by
the outgoing column applies once per group after aggregation. Other columns
use sorted row indices and a forward cursor, or binary search for sparse
probes. A row may need sorting on three columns. This costs extra work
when keys are mostly distinct.

Storage grows linearly with input rows. The native version assumes counts
and sums of absolute products stay within 2^120 at every intermediate step.
