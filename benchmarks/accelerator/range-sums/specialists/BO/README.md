# Packing volume for every three-tray set

Fix the largest size index k ≥ 2. There are k(k−1)/2 choices of two smaller trays. Each smaller index appears in k−1 choices, so the mean sum of the two indices is k−1. Including the largest gives 2k−1. Height is affine in that sum. Multiplying the mean height by the common outer footprint gives a cubic mean volume P(k).

The specialist reads the initial dimensions, common pitch and height increments from the expression. It constructs a cubic Q by matching coefficients in

    (k+1)Q(k+1) − (k−2)Q(k) = 60P(k)

Multiplying by k(k−1)/120 turns the left side into consecutive differences of F(k) = k(k−1)(k−2)Q(k)/120. The right side becomes the total volume for outer size k. Since F(2) is zero, F(n) is the required integer sum in cubic millimetres. Fewer than three sizes give zero.

This uses a fixed number of integer operations, with larger operands for larger catalogues. It assumes the specified nested tray ranges and dimension formula.
