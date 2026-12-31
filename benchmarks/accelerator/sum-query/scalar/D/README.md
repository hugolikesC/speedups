# Scalar sums on comparison trees

This adaptation of BH returns one integer. It removes root grouping, label sorting and the mandatory count pass. A comparison against a singleton becomes a filter. Identical powers combine, and independent trees reduce to scalar factors. When the remaining terms differ only in one table, the solver combines their signed values there before joining.

For each monomial, powers of fields from the same row multiply together. Given that row, child choices are independent, so their conditional sums multiply. A child with no requested powers supplies its count. Equality uses buckets. For `!=` the solver subtracts the matching bucket from the total. Ordered comparisons use sorted prefixes with explicit tie rules. Duplicate rows retain their multiplicities. A zero signed sum can eliminate every term only when they share that factor.

Repeated subtree powers can reuse two vectors per edge within a call. Many distinct powers can cause rescans. Sorting and planning can outweigh the savings on tiny inputs.

Run `python3 -IBS -bb check.py` for exhaustive small comparisons and analytical large cases.
