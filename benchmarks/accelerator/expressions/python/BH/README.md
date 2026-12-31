# Streaming exact sums through a comparison tree

Expand the expression into signed monomials, combining equal powers. Unconditional edges split off independent components. Reduce each component to scalar counts and sums before processing the grouped tree. This can cancel terms before later scans.

Within a component, each child supplies one value per parent row. Equality uses key buckets. For `!=`, subtract the matching bucket from the total. Ordered comparisons sort once and use binary searches with the appropriate tie rule. When few prefix lengths are needed, accumulate only at those boundaries.

First compute counts. Only a zero count proves a row has no extension. A sample can suggest compressing repeated rows, but merging requires equality on every relevant field and retains multiplicity. Branches absent from the expression contribute their counts.

For each monomial, multiply fields within the same row. Given that row, child choices are independent, so their sums multiply. Group these contributions at the root. Each edge can retain one extra vector for consecutive terms with identical subtree powers.

Let D count input rows plus parent positions across edges, T distributed terms and F expression nodes. Expected work is O(D log(D+1) + T(D+F)) with ordinary hashing and unit-cost arithmetic. Auxiliary storage is O(D+T) at bounded depth. Large integers, many distinct terms and sorting for small batches can dominate.
