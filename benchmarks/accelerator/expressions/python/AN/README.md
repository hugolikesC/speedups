# Prune infeasible rows before summing a join tree

First work from leaves to root. Keep a parent row only if each child has a compatible surviving row. Equality checks membership. For ordered comparisons, one extreme suffices. A different value always exists if a child has two distinct keys. These tests suffice because sibling subtrees are independent given the parent row. Walking back down removes children that no surviving parent can use.

Sort surviving rows on ordered edges. For a parent less than its child, reverse the child order so larger values come first. Binary search selects a prefix, with ties included only for inclusive comparisons. Equality uses buckets. Disequality subtracts a bucket from the whole sum.

Expand the polynomial and combine like terms. For each monomial, multiply fields within each physical row and multiply by the matching child sums. Distributivity gives the sum over combinations. Reuse subtree results when their exponents agree. Sum independent components separately and combine newly identical terms. The constant monomial counts matches even when signed contributions cancel.

For N rows, L expression nodes and T distributed terms plus one, expected work is O(N log N + T(N + L)) with unit-cost arithmetic and bounded table count. Space is O(T(N + L)). Dense joins can waste pruning passes. Many terms and large integers increase arithmetic and storage costs.
