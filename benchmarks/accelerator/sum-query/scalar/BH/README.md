# Summing comparison trees without output groups

This adaptation of CO returns one integer. It drops the root grouping index, sorted labels and compulsory count calculation. A term still counts every matching row in tables where it has no arithmetic factor.

Keep calculations on one row together. Expand mixed expressions into signed products and combine identical products. Given a parent row, choices in separate child branches are independent, so their weight sums multiply. Equality uses keyed totals. Exclusion subtracts an equal bucket from the total. Ordered comparisons use sorted boundaries and cumulative sums.

An independent component contributes one scalar per distinct product within it. Fold these into the coefficients and merge terms before planning the next component. For larger roots the solver can move the final sum toward the tables where products differ. Reversing each comparison preserves the permitted pairs and lets the common side send one result vector.

One product skips sharing bookkeeping. For very small inputs, planning may still dominate. Many distinct projections increase storage, and reversing an edge can make its index larger.
