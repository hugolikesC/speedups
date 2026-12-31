# Exact controls around the signed minimum

Let L be −2⁶³, H be 2³², T be 10¹⁵ and P be T divided by three, rounded
down. The answers below follow from the recurrences. The checker separately
composes homogeneous matrices with exact integers.

| Control | Expected fields | Derivation |
| --- | --- | --- |
| laggedlimits | (−512, −2²⁷, −2⁴⁵, L, −L−1) | Three delays each multiply by 2¹⁸. The fourth negates the preceding value and subtracts one. |
| resetprefix | (L−1, 2⁴⁶−2²⁹+4096) | A reset supplies 4096. The three remaining steps scale by 2¹⁷ each, with a final sign change and subtraction. |
| swappedlimits | (L+1, L) | Each pair subtracts 18448 from both fields. The starting offsets absorb the division remainder before the final swap. |
| insideminimum | (L+1, H, 0) | The increasing counter contributes H(H−1)/2 and the alternating flag contributes H/2. Together they subtract 2⁶³ from one. |
| belowminimum | (L−1, H, 1) | The opposite flag phase has the same total over an even run. Starting at −1 crosses the boundary. |
| cancelledramp | (L+3, −9224, 999999, 999999) | Equal fields cancel in every update. The first field loses 9224 per step while the two opposing matrix coefficients grow quadratically. |
| opposingsums | (−T(T+1)/2, T(T−1)/2) | The field sum decreases by one each tick. The first field accumulates the new sums and the second negates the preceding first field. |
| staggeredtotals | (−(P−1)P(P+1)/6, P(P−1)/2, P) | Every period increments the third field and sums its old values into the second. One extra subtraction includes the last triangular total. |

For each schedule the checker also forms the two-period matrix Q and
verifies (Q−I)⁴Q³ = 0. Multiplying by more powers of Q shows that fourth
differences stay zero after the initial delays. Each fixed phase therefore
grows at most cubically, including partial periods.
