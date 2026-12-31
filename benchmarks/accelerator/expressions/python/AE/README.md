# Sharing subtree sums across grouped formulas

Expand the formula and combine like terms. Six bits per field hold every possible exponent because a valid expression has at most 48 leaves. At each table, keep only powers belonging to its subtree. Monomials with identical powers there share a result for every parent row. Release cached columns after their last use.

For a fixed row, the children are independent. Multiply their matching sums, then multiply by that row’s local powers together to preserve correlations. The all-zero exponent vector counts physical matches. It determines which groups survive cancellation.

An unconstrained edge separates a component whose sums fold into coefficients. Equality uses key totals and inequality by exclusion subtracts those totals. For ordered comparisons, sort the child once, choosing the direction that makes matches a prefix. Binary searches include or exclude ties. At the root, terms sharing all descendant powers combine before multiplication. For example, two root fields can share one weighted child sum.

Let R count input rows plus parent rows per edge and K count distributed terms plus one. After expansion, expected work is O(R log R + KR) with O(KR) storage, assuming constant-cost arithmetic and ordinary hashing. Many distinct powers reduce sharing, large integers increase arithmetic costs and planning can dominate tiny inputs.
