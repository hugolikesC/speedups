# Choosing a root for a scalar sum

This adaptation of AA keeps its packed exponents and removes the separate count pass, root grouping and label sort. Equal monomials combine before reading columns. Independent components contribute scalar factors. After each component, identical remaining monomials can cancel.

A projection retains only the exponents on one side of an edge. The planner scores each possible root by the number of distinct child projections per edge weighted by the combined row counts of its endpoints. In the six-table chain test, putting the three monomials at the root reduces the planned projections across five edges from fifteen to five.

A single projection uses direct buckets. Multiple projections share comparison boundaries. Given one parent row, sibling choices are independent. Multiplying their sums with fields from that same row preserves correlations and duplicates. An unused subtree supplies its multiplicity. A zero signed sum can eliminate one contribution without proving the join empty.

Planning can dominate tiny jobs. The score ignores key frequencies, integer widths and the memory cost of retained vectors.
