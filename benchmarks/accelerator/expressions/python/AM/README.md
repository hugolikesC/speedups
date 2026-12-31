# Grouped arithmetic over a tree of joins

The planner expands the expression into signed monomials, folds single-row fields and substitutes parent keys for equal child keys. Six bits per field hold every exponent because a formula has at most 48 leaves. Adding packed exponents multiplies monomials. Equal terms combine before any joins.

For each monomial, a child sends its sum over qualifying subtree selections to each parent row. Fields from one row multiply together before aggregation. Given that row, sibling selections are independent, so their sums multiply. The constant monomial counts selections separately, preserving groups even when contributions cancel.

Equality uses sums by key. Inequality by exclusion subtracts those sums from the whole. Unconstrained children send one scalar. Ordered joins sort once and reuse prefix boundaries. For parent >= child, the right insertion point includes every equal child. A single parent threshold needs only a filter. A leaf supplying counts alone can sort just its keys.

Each subtree evaluates distinct projections of the requested monomials. Shared messages expire after their final use. Single-use messages can stream into the next operation.

With N input rows and M surviving monomials including the count, expected work after expansion is O(N log N + MN) under the fixed table and degree limits. Storage is O(MN) integer slots. Large powers increase integer costs. Many distinct projections limit reuse, and sorting can dominate small queries.
