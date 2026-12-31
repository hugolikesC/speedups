# Summing out each source at its last product

The planner marks which tables each subtree reads, substitutes singleton rows and folds constants. It packs field exponents into seven bits each. An expression has at most 64 leaves, so adding two packed keys multiplies monomials without carrying between fields. A single monomial bypasses the caches.

At a multiplication, both operands retain any table they share until their factors meet. A table needed by an enclosing product also stays symbolic. All other sources can be summed independently by distributivity. Addition and subtraction multiply each branch by the row counts of missing sources being summed. Unused tables supply their counts at the root.

A closed product over one table streams its operands in row order. For example, raising a sum of two fields to the eighth power needs no expansion. The cache holds scalar totals for distinct local products. Many different products over one large table can still require repeated scans. On tiny inputs planning can dominate.
