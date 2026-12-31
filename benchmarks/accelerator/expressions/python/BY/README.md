# One threshold order for all terms

Assign ranks to distinct parent keys. Sort a column once if any child compares against it by magnitude. For a strict greater-than test, a child contributes starting at the first parent key strictly above it. An inclusive test starts at equality. Reverse the scan for less-than tests. Each child row keeps its boundary slot. Scatter weights into those slots, accumulate, then gather in original parent order. Equality uses exact slots and `!=` subtracts matches from the total. An unconstrained edge returns a scalar.

Run counts first so cancellations preserve matching groups. Expand the formula into signed monomials. Six bits per field hold all possible exponents. Equal join fields can share a symbol because every matching selection gives them identical values.

Evaluate each monomial on its original rows. Given a parent row, child choices are independent, so their conditional sums multiply. Omitted branches contribute counts. Reuse identical subtree projections through their last consumer and share products of omitted counts.

Let S count rows plus both endpoints’ table lengths per edge, T count distributed terms and D count expression nodes. With expected dictionary costs and unit integer arithmetic, time is O(S log S + T(S + D)) and auxiliary space O(T(S + D)). Many distinct projections consume memory. For short inputs, planning can dominate.
