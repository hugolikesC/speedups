# Checked sums over tree joins

`Try` rewrites equal keys as the same variable, distributes products and combines like terms. A pass from leaves to root drops rows with no matching descendants. A reverse pass removes unreachable rows. A fixed key turns a join into a filter. When all surviving parents select the same children, that subtree supplies one independent subtotal.

For each term, a row multiplies its own fields by matching child sums. Equality uses key buckets, exclusion subtracts a bucket from a total, and ordered comparisons use sorted prefixes. Each physical row contributes separately. Adjacent terms reuse unchanged subtree sums. No matching pairs are materialized.

At leaves with up to two field factors, absolute sums are bounded by 16,384 times one trillion. Elsewhere signed arithmetic checks overflow. An overflowing intermediate can cause `Try` to return `(0, false)` for an exact retry even when the answer fits.

For N rows and M collected terms, expected work after expansion is O(N log(N+1) + MN) with O(N) storage under the fixed schema limits. Sorting can dominate short queries.
