# Scalar sums without a mandatory count

This solver adapts V's polynomial projection to one integer answer. It combines
equal monomials and replaces a child equality key with the matching parent
field. Each child supplies coefficients of terms outside its subtree. A count
is needed only when a term uses that child's multiplicity alone. The first
slot can therefore hold a signed sum. The root never groups or sorts labels.

A single child coefficient streams as a multiplier shared by every term.
Wider messages stay in separate columns aligned with physical rows. This
keeps repeated fields correlated without copying rows. Independent scalar
factors multiply the final answer once. A common threshold needs only one
filter. An exclusion subtracts its matching bucket even when the overall
sum is zero.

Given a parent row, sibling choices are independent. Distributing their
sums preserves duplicates and signs. Wide expansions can still require
many columns. Sorting distinct thresholds, testing for common keys and
evaluating rows with zero multipliers can cost more than a short direct scan.
