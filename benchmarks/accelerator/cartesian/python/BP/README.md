# Summing out tables inside the expression

Suppose a, b, c and d come from four independent tables. To sum (a + b) × (c + d), first multiply the sum of a by the number of b rows and vice versa, then add. Repeat for c and d. Multiplying the two resulting integers avoids constructing four expanded terms.

Each subtree records its tables. Multiplication keeps the fields of shared tables symbolic until both sides have contributed their factors. Addition permits separate sums, with row counts for missing tables. Seven bits per exponent fit all 64 possible field occurrences. Adding packed keys multiplies monomials.

As each table becomes independent, the solver sums its field products in matching row order. This preserves correlations and duplicate rows. Local sums are cached only within the call. A single monomial skips cache allocation entirely.

If many products share the same tables, most terms can remain symbolic. Distinct powers can require repeated scans. Tiny inputs may cost more to plan than to enumerate.
