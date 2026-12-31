# Extra time for page reviews

Each candidate costs three seconds per line beyond each shorter reference. Only the fourth field matters. Duplicate rows count separately.

Tiny inputs use direct comparisons. Disjoint ranges and constant columns admit simple sums. Otherwise the solver shifts both columns by their common minimum. For a candidate of shifted length x, the surplus is x times the number of earlier references minus their length sum. Ties contribute zero.

A histogram handles spans up to twice the combined row count N. Wider spans use tagged lengths, with comparison sorting through 512 entries and two radix passes above that. Identical length sequences need one sorted copy. At rank i among n lengths, the coefficient is i minus the number of later positions.

Work and storage are O(N) with fixed cutoffs. Counters fit 32,768 entries. Even summing absolute rank products stays within 2,000,000 × 16,384². Tripling this bounds every signed intermediate and result by 1,610,612,736,000,000. The solver returns a fresh big.Int.
