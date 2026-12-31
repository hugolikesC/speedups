# Sharing comparison boundaries across grouped sums

Expand the expression into signed monomials. A key reserves six bits per field for its exponent. With at most 48 leaves, adding keys multiplies monomials without carrying between fields. Equal terms combine.

Each edge gets a plan shared by counts and all terms. Equality uses key buckets. Inequality by exclusion subtracts the equal bucket from the total. Ordered comparisons sort the side with fewer distinct keys. With sorted child keys, a binary search finds the prefix each parent accepts. With sorted parent keys, each child enters a bucket at the first accepting parent. A cumulative sum then gives every answer. Reversing ranks handles suffixes. Strict and inclusive comparisons use opposite boundaries at ties.

For a fixed parent row, child selections are independent. Multiply their sums with that row’s field powers before grouping. This preserves correlations within rows and counts duplicates separately. The constant monomial gives counts, so cancellation never removes a valid group.

With at most eight tables, N rows, E expression nodes and T distributed terms, expected work is O(N log N + T(N + E)) integer operations. Storage is O(N + T) with four cached projections per child. Numerous distinct projections can require repeated scans. Small inputs can spend most of their work preparing indexes, and large integers increase arithmetic costs.
