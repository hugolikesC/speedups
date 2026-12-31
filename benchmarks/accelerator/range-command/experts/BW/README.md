# Summing alignment error across triangular panels

In row r the stitch positions run from −r to r. Opposite positions cancel the cross term between centre displacement and pitch difference. The row contributes (2r + 1) times the squared centre displacement, plus the squared pitch difference times r(r + 1)(2r + 1)/3.

This cubic gives a quartic total in n. The solver evaluates six times the total by Horner’s rule, then divides exactly. The result is in square micrometres.

The absolute coefficients of the numerator are at most 16128, 232704, 8827200 and 58176 in descending order. Limiting native powers to 2⁴⁸ bounds each partial result below 4.56 × 10¹⁸. Larger stages use arbitrary precision.

The operation count is independent of row count. Integer widths still affect cost. The cutoffs assume at most 10¹² rows and absolute offset, drift and gap limits of 1200, 24 and 120 respectively.
