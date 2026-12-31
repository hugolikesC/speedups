# Sharing polynomial sums across a join tree

Expand the expression and collect coefficients by monomial. A signature packs six bits per column exponent. At most 48 leaves fit in 95 nodes, so adding signatures multiplies monomials without carries. The zero signature counts selections even when contributions cancel.

Cut unrestricted edges and fold each independent component's scalar sums into the remaining coefficients. Within a component, remove rows lacking a compatible child in any branch. Save each surviving parent's bucket offsets. Equality selects one bucket. The `!=` operator subtracts that bucket from the total. Ordered comparisons select prefixes in ascending or descending key order, with binary search handling strict endpoints.

Mask each signature to the columns in a subtree. Evaluate each distinct projection once, caching repeated vectors until their last use. Gather cached vectors in parent order when that fits the same space. Multiply local factors on one physical row. Given that row, child choices are independent, so multiplying child sums counts every combination with its correct weight.

For N input rows and S signatures including counts, bounded arity gives expected O(N log(N+1)) setup and output ordering, then O(NS) arithmetic operations. Space is O(N) plus live cached vectors, at most O(NS). Many distinct projections reduce reuse. Large powers increase integer costs. Even small joins pay for planning.

Run `python3 -IBS -bb check.py` for exhaustive comparisons on tiny inputs and large closed forms.
