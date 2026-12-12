# When quick proofs save time

An exact calculation sometimes asks for much less information than the full algorithm produces. A nonzero determinant modulo one prime proves a matrix is invertible. To round a sum of fractions down, an interval contained in one integer bin is enough. Try a bounded proof, accept only a definite answer and send everything else to the complete method. This works on a single new request with no history.

The gain depends on what already runs. Full arithmetic used 3.27 times as much CPU time on the mixed matrices and 5.56 times as much on the mixed totals. Against the fastest fixed policy for each mixture the ratios were 1.08× and 1.01×. Most of the gain came from the certificates themselves. On the second task the best fixed policy essentially tied the adaptive one.

## Reuse the matrix elimination

The matrix probe works modulo p = 32749. A complete set of pivots proves invertibility over the rationals. A missing pivot gives a candidate column dependence. Check it with ordinary integers. An exact zero residual proves singularity, while a modular zero alone can simply mean that p divides a nonzero determinant.

If only the final pivot fails, let B be the matrix after row swaps. The elimination supplies right and left null vectors v and w. At precision m = pʲ, Bv and wᵀB both vanish modulo m. Singularity would force wᵀBv to vanish modulo m² as well. The leading block is invertible modulo m, so a primitive integer null vector would have to agree with a unit multiple of v modulo m. Multiplying by wᵀB gives the extra factor of m.

A nonzero remainder now proves invertibility. Otherwise up to two rounds of triangular solves lift the vectors from p to p² and p³. This checks divisibility through p⁶ with one cubic field elimination and quadratic work per lift. Those are counts of arithmetic operations. Integer size matters for actual timings.

Of 20 mixed matrices of order 18, 12 finished at the first stage, three after one lift and two after both. Three needed full Bareiss elimination. Median CPU time per request fell from 1232.95 to 376.80 microseconds. A strong control using the larger prime 1073741789 and one lift took 407.90. The mixed inputs include short and long exact dependencies and permutations that change how easily a relation can be recovered.

Failure can be expensive. Two stress cases share all residues through p⁶ but have opposite answers. In the nonsingular case the probe plus fallback took 1627.5 microseconds against 1252.4 for full elimination. A fixed test using 65537 took 142.0. Choosing a different prime can matter much more than tuning the number of lifts.

## Round once after adding

For 128 signed rational amounts, scale each by a power of two, round each down and sum the results. The scaled exact total lies between that sum and the sum plus 128, with the upper endpoint excluded. Divide the smallest and largest possible integer parts by the scale and round down. If they agree, the answer is exact. Try a short scale, then choose a larger one from the denominators. If both bounds straddle an integer, add the fractions in a balanced tree.

Thirty of 50 mixed totals finished on the first pass, fifteen on the second and five needed the tree. Median time fell from 356.48 to 64.16 microseconds. A single pass sized from the middle denominator took 64.82. Near a rounding boundary this sample policy took 30.7 microseconds against 51.4 for two passes. On exact integer totals that defeated both bounds, probing cost 441.4 against 382.1 for the tree alone.

## Reproduce

Run `python3 -B check.py` and `python3 -B bench.py --seed 980731 --rounds 7` with standard Python 3.10 or later. The recorded run used CPython 3.15 on arm64. Each round shuffled method order. Medians include setup and fallback but exclude input generation and independent checks. The best fixed method is chosen by its median over the mixture. The inputs test specific costs and failure modes. They give no universal speed guarantee.