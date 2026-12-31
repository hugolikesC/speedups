# Projecting only the terms needed for a scalar sum

This adaptation of BP keeps its packed field exponents and combines local
products with proportional exterior polynomials. It includes the constant
monomial in that step. For example, a child contributing x + 1 can send one
sum. A child absent from a term still contributes the number of matching
choices for that term.

Each child summary is aligned with physical parent rows. This keeps fields
from one row together and preserves duplicates. Given the parent row, sibling
choices are independent, so their summaries multiply. Equality uses buckets.
Ordered comparisons use strict or inclusive prefix boundaries.

A fixed comparison key turns the condition into a filter on the other table.
Uniform contributions become scalar coefficients, and zero terms disappear.
The final join streams into the sum without grouping or sorting root labels.

Independent choices require no join index. Sorting can dominate small
queries. Many distinct exterior factors can still require a column per term
at intermediate joins, and large signed products increase integer costs.
