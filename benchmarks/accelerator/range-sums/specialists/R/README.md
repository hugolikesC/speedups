# Foam area for a stepped theatre wall

Bay i has tiers 0 through i. The specialist reads the number n of bays from the outer bound. It extracts the face count F, initial sheet dimensions W and H including both margins, and width and height increments A and B from the expression.

Adding the heights of the sheets in one bay gives (i + 1)(2H + Bi)/2. Multiply by F(W + Ai) to obtain that bay's area in square centimetres. Over all bays, the sums of (i + 1) times 1, i and i² respectively equal n(n + 1)/24 times these three factors.

* 12
* 8(n − 1)
* 2(n − 1)(3n − 2)

Substitution leaves a quadratic in n − 1 after extracting the common factor. The final division is exact because the original sum counts whole square centimetres. The number of arithmetic operations stays fixed as integers grow. This shortcut assumes the application's triangular layout and expression structure.
