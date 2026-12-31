# Exact nested sums with falling factorials

The solver collects like monomials in a sparse polynomial. Four bits per exponent suffice because total degree never exceeds ten. A constant zero stop empties the sum. A constant stop of one fixes that index at zero, including in later bounds.

Eliminate the innermost index first. Stirling numbers of the second kind expand each power into falling factorials. Summing a falling factorial of order k up to an exclusive bound B gives B(B−1)…(B−k)/(k+1) by telescoping. Descending Horner steps share each affine multiplication across all terms.

Scaling by the least common multiple of the divisors postpones exact division. The largest power before summation is nine. Each scale is at most 2,520, so scaled Stirling numbers fit in 40 bits and five scales together fit in 57 bits. Polynomial coefficients use arbitrary precision.

Products can visit every pair of input terms. Elimination takes at most ten passes per loop, each proportional to the current term counts times the bound width. Large offsets increase integer sizes without increasing the pass count.
