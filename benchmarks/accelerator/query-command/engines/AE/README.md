# Summing independent choices before joining larger tables

An unrestricted edge separates two independent sets of choices. The solver expands the expression, identifies equal fields and processes smaller components first. It sums each distinct local product once. Terms with identical remaining factors then combine and may cancel before another index is built.

Within a component, each physical row contributes the product of its own fields and its child totals. Fixing that row makes sibling choices independent. An omitted subtree contributes its matching count, preserving duplicates. Equality uses parent key buckets. Exclusion subtracts the equal bucket from the total. For ordered comparisons, each child starts contributing at its first eligible sorted key. Prefix sums recover every parent answer.

Small values use signed 64-bit arithmetic with range checks or proven bounds. Larger values use fresh arbitrary-precision integers.

For N rows and T expanded terms, expected work after expansion is O(N log N + TN) with fixed table and degree limits. Two cached vectors per edge keep storage linear. Wide products and repeated scans can dominate.
