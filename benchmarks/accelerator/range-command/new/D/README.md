# Calibrating a camera with joined gauge strips

A workshop tests every unordered pair of strip lengths from one to n
cells, including equal lengths. The longer strip goes on the left. Both
strips have the same orientation, with one mark at a fixed inset from
each cell's left edge. Pitch and inset are in millimetres.

The camera uses the join as the origin. Fitting a pixel scale through
that origin requires the sum of squared mark distances in square
millimetres. For lengths a and b there are a + b marks, with the join
after the first a cells.

The specialist counts how many pairs contain each mark position on each
side. The weighted squares simplify to a polynomial sum with a fixed
number of integer operations. The model assumes no gap or missing marks
and computes only the fit denominator.

Run `python3 -IBS -bb check.py` for literal comparisons and a separate
finite difference check at large sizes.
