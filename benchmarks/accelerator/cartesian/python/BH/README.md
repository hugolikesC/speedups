# Column sums for products of independent tables

Expand the expression and collect equal monomials. Each column exponent occupies one byte of an integer. A binary formula with 127 nodes has at most 64 leaves, so adding exponent codes cannot carry into another column.

Eliminate smaller tables first. For every distinct local product, multiply fields from the same row and sum over rows. This preserves correlations and duplicates. Independent choices from other tables distribute over that sum. An absent factor contributes the row count. Combine matching terms again after each elimination so cancellation can remove later work.

A single use streams the column. Repeated uses share tuples of references for one table at a time. Integer dot products use `math.sumprod` when available or `sum` over mapped multiplication. Dense single-table formulas can stream the original expression after planning. Expansion still costs work, and many distinct local products can require repeated scans. The choice to stream counts operations without estimating integer sizes.
