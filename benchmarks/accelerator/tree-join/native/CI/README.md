# Sharing parent keys across a tree join

Assign one slot to each distinct key in a parent column. Siblings using that column share the index. Narrow key ranges use an array and sparse ranges use a hash map. A leaf scans its rows into matching slots, using a single accumulator when the parent needs one key.

Each slot stores a count and a sum of weight products. For a fixed parent row, independent child choices multiply both quantities by distributivity. Alternative rows add both quantities, preserving duplicates. Children keyed by the grouping column can contribute after grouping because their factors are constant within each group. Only a zero count eliminates a group.

The method sorts the surviving root labels and never builds the full join. Deep branches retain parent rows and indexes during recursion. Storage scales with input rows. The native version assumes intermediate counts and absolute product sums fit the supplied bound of 2^120.
