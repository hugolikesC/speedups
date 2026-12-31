# Total foil length by finite differences

Each rule contributes the panel pitch times the dot’s zero-based panel index, plus the inset in millimetres. For k panels per side and extents L and R, there are m = L + R + 1 possible dots. Their indices sum to m(k − L) + m(m − 1)/2. Summing over both extents and then over k raises the polynomial degree by at most three. The index total therefore has degree at most five and the dot count at most four.

Six small sizes determine both polynomials. Counting permissible band endpoints for each dot gives leading forward differences (0, 8, 46, 92, 78, 24) and (0, 8, 19, 18, 6, 0). Entry j multiplies C(n, j). Factoring these sums gives a shared denominator of 60 and exact integer division.

The formula assumes nonnegative n, uniform pitch and fixed inset. Only integer width grows with n.
