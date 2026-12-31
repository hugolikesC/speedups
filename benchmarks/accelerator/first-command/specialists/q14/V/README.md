# Printed length for a run of grandstands

Let p be seat pitch and w the width of the first strip, including both folds.
For bank b and row r numbered from zero, summing the arithmetic progression
of strip widths gives

    w + (w+p)(b+r) + p(C(b,2) + br + C(r,2)).

Here C denotes a binomial coefficient. Over indices i from zero through m−1,
the sums of 1, i and C(i,2) are m, C(m,2) and C(m,3). Applying these rules
separately to b and r and expanding gives the length for one kit.

    w C(m,1) + (6w+5p) C(m,2) + (6w+18p) C(m,3) + 14p C(m,4)

Pascal's identity telescopes each C(m,k) over sizes one through n to
C(n+1,k+1). Factoring this sum gives the single exact division in the code.
The operation count stays fixed as orders grow, though integers get wider.
The formula assumes one complete kit per size, uniform pitch and folds,
and no cutting waste.
