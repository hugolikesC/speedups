# Contracting a tree of arithmetic joins

Expand the formula into monomials, collecting coefficients by column
exponents. Process tables in reverse order so each child finishes before
its parent. A child sends counts and sums indexed by parent row. Terms
with identical factors outside its subtree can share a single weighted
sum. Each contribution multiplies fields from one physical row before
summing. Given that row, separate children have independent choices, so
their contributions multiply. Counts remain separate through cancellation.

Equality uses key buckets. Inequality uses sorted buckets and cumulative
sums. For example, a parent strictly below its child needs the suffix
after all equal keys. Disequality subtracts the equal bucket from the
total. When every parent selects the same rows, each projected sum becomes
a scalar and its count multiplies the final group counts.

Chains pass a single child column directly. Stars reuse sibling products.
When every incident comparison and the output use one column, heavily
repeated keys can share a representative for lookups. Local products
still sum over every original row.

Let N count input rows, B count rows at both ends of each edge plus root
rows, and T count expanded terms. With bounded expressions, expected
dictionary costs and unit-cost arithmetic, work is O(B log(N+1) + BT)
and space is O(BT). Wide expressions, large integers and mostly distinct
keys can make setup and intermediate columns costly.
