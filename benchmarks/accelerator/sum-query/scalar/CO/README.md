# Scalar sums over independent join trees

This AY variant removes the unconditional count pass, root grouping and label sort. It expands the expression into signed products, replaces singleton fields with their values and drops cancelled terms. Singleton rows still participate in comparisons.

An unrestricted edge splits the query into independent trees. Starting with the smallest tree by row count, sum each distinct local product and substitute the result into the remaining polynomial. Products that now agree combine before the next scan. An unused tree still contributes its number of valid selections.

Within a tree, multiply fields from the same row together. Child choices become independent once that row is fixed. Equality and exclusion use key totals. Ordered comparisons use cumulative sums. A single projection streams through the tree. Repeated projections reuse AY's row selections and prefix boundaries within the call.

For fixed expression size, expected work is linear in rows plus sorting and binary searches. Many distinct products can require several vectors per edge. Planning can dominate very small inputs.
