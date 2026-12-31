# Squared line-length differences at equal depth

Group the shorter table by directory depth. For each group keep its count c, width sum s and sum of squared widths q. A width x in the other table contributes q + x(cx − 2s). Every occurrence counts. Compact depths use offsets and sparse depths use a dictionary. Expected work is linear in both lengths and storage is linear in the shorter length.

If both tables agree row by row on depth and width, each group contributes twice (cq − s²). Compare q to the signed limit divided by c. Since s² cannot exceed cq, this protects both products. Larger products use arbitrary precision.

Widths have magnitude at most 10⁶. Hence |s| ≤ c·10⁶, q ≤ c·10¹² and |x(cx − 2s)| ≤ 3c·10¹². Each contribution fits signed 64 bits since c ≤ 16,384. Transfer partial sums to arbitrary precision before addition could overflow. Final doubling also uses arbitrary precision.
