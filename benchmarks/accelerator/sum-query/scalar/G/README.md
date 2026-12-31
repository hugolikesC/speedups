# Summing a formula across related tables

This adaptation of the BJ grouped solver returns one integer. It avoids building and sorting root groups and skips a separate count pass. A predicate against a single row filters the opposite table. The solver expands the formula into signed products and collects like terms. Independent components fold into coefficients, so cancellation can remove terms before the next join.

Each child supplies a sum per parent key. A single sum per equality key uses a dictionary directly. Several sums share bucket indices. Ordered comparisons use prefix sums over the smaller distinct key domain. For unequal keys, subtract the equal bucket from the total.

Given a parent row, sibling choices are independent. Multiplying child sums by that row’s field product preserves correlations and duplicate rows. Unused rows still contribute multiplicity. Factors shared by every term at a node combine once. Other repeated projections cache bucket sums.

Many unrelated terms require repeated scans. Distinct thresholds increase sorting costs, and large powers increase integer costs. Run `python3 -IBS -bb check.py` for exhaustive small comparisons and analytical bounds.
