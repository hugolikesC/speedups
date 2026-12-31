# Ribbon for a suspended stage lattice

A stage crew dresses a cubic frame with n levels of n rows and n columns. Each attachment carries one ribbon strip plus one for each row and column crossed from the starting corner. This creates a diagonal gradient. Each strip folds over a rail. Its cut length includes the wrap and two equal tails. Higher levels have longer tails, and successive strips in a bunch add a fixed stagger. All lengths are in millimetres.

Each level contains n³ strips. The average level index is (n−1)/2. At row r and column c, strip indices sum to (r+c)(r+c+1)/2. Expanding and summing over the square gives n²(n−1)(7n+1)/12 per level. The reference combines all levels and both tails before dividing exactly.

The total excludes cutting waste and roll changes. Large sizes exercise integer arithmetic. A separate check extrapolates from six small cut lists using finite differences.
