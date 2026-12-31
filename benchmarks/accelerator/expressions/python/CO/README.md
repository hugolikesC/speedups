# Combining rows by the fields a join can see

Keep arithmetic on one table together. Expand mixed expressions into signed products, collect equal products and reserve the empty product for counts. Evaluate local factors on aligned rows so repeated fields stay correlated. Products with identical factors inside a subtree share its result vector until the last use.

A sample of up to 64 rows guides compression. Only exact equality on every relevant field permits replacing rows with a representative and its multiplicity. Rows agreeing just on the join and grouping fields can still share child lookups after their local contributions are summed.

Process children before parents. Equality uses a key index. Inequality by exclusion subtracts the equal bucket from the total. Ordered comparisons use sorted prefixes or suffixes with strictness set by the search boundary. For few parent thresholds, combine child keys at the first threshold they satisfy, then accumulate. Unconstrained choices contribute a scalar.

For a fixed parent row, the child choices are independent, so their sums multiply. Add contributions by outgoing key. Only counts determine whether a group survives.

For N input rows and T products, expected work is O(N log N + (T + 1)N) with bounded formula size and unit-cost arithmetic. Storage is O((T + 1)N). Mostly unique fields can waste compression work. Wide products and large integers increase costs.
