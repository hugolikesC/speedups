# Scoring leftward slides

A game designer compares scoring rules on an empty triangular board. Its n rows have widths 1, 3, 5 and so on. A token slides left from any square to any earlier square in its row. Column j, numbered from zero, awards base plus rise times j points. The first square entered pays once, the second twice and so on. The total counts every move separately. Staying put earns nothing. There are no blockers or opponent turns.

For width w, a visit to column j allows j+1 destinations. Possible starting squares give multipliers from 1 through w−1−j, summing to C(w−j,2). Since j(j+1) equals 2C(j+1,2), Vandermonde’s identity gives a row total of base times C(w+2,4) plus twice rise times C(w+2,5).

The specialist sums odd widths with a polynomial. Its value starts at zero and its forward difference equals the next row’s score. The checker independently extrapolates totals counted by square.
