# Signed shears and exact counter limits

A shear subtracts a multiple of one counter from another. Reversing the source, destination or both afterwards produces different period maps.

* **sourceflip** subtracts 21 before negating the source, giving (−17, −7).
* **targetflip** negates the destination. Each pair of periods adds (6, 12). The final two steps give (1, −17).
* **upperedge** reverses both counters. After 2⁴⁸ periods the reversals cancel and the first counter has gained 2⁶³, giving (2⁶³ − 1, −1).
* **loweredge** subtracts twice each odd number. The result after 2³¹ steps is (−2⁶³, 2³² + 1).
* **mirroredsteps** has k = 5 × 10¹⁴ shears and an odd number of reversals. Before the overall negation, the middle counter is 17 + 10¹²k. The first is 12 − 999983 times the sum of the k previous middle values.
* **alternatingtotal** pairs source values summing to 13. After h = 166666666666666 pairs, one more period and one shear give (−70 − 91h, 22, 90 + 14h − 91h²).
* **widechain** uses a shift that vanishes after sixteen links. At t steps the coefficient j positions to the right is (−1)ᵗ times the binomial coefficient choosing j from t times (−1000000)ʲ. Growth has degree at most fifteen.
* **roundtrip** rotates about (9, 2) every sixteen steps. Four further quarter turns and two residual shears give (5, −12).

Run `python3 -IBS -bb check.py`. Independent matrix products check the full tuples and the 4,096-bit limit. Literal steps check the formulas at every short prefix.
