# Summing rounded charges by strips

Write Bi(x) for the binomial polynomial choosing i from x. Integer division separates the rounded quantity into an affine part and a staircase z. Charge the full height first. At strip j, the first occupied index is L. The missing prefix for Bi(x)Bk(z) contributes B(i+1)(L) times B(k−1)(j). This follows by differencing the second factor and summing the first.

Transposition swaps coefficient pairs. The solver drops pure index terms, skips unused moments and finishes a single strip directly. Euclidean reduction takes logarithmically many steps and constant integer storage. Large intermediate coefficients still increase arithmetic costs.
