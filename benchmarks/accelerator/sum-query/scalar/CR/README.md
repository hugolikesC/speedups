# Summing one polynomial over a join tree

This adaptation of BD keeps its fixed-row filters, equality substitutions and packed powers. It collects cancelling terms before building join indexes. The root returns one scalar per surviving monomial, with no grouping, sorting of output labels or mandatory count. An unused subtree contributes its number of matching choices.

Each child returns one sum per parent row. Products within a row use aligned columns. Given that row, choices in different child subtrees are independent, so their sums multiply. Independent components fold into the coefficients. An all-zero contribution can skip later siblings for that term.

Equality shares key positions across sums. Ordered comparisons reuse sorted positions and prefix sums. When children outnumber parents by more than four to one, a memory heuristic sorts distinct parent thresholds and assigns each child to its first accepting threshold.

Only repeated requests retain results for another term. Wide polynomials can still require many passes and large vectors. Sorting and planning can dominate small queries. A single selection takes a direct path.
