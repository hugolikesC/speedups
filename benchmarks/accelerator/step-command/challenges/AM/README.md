# Constant drift across repeated counter updates

Each answer in `stress.py` follows from a whole period and its remaining steps. All rows of a step read the same old state.

| Case | Derivation |
| --- | --- |
| tinytransfer | The first two steps give (4, 1) and (9, 0). Stop before the reset. |
| tinydrift | A pair adds (5, 2, 12). After two pairs the state is (8, 9, 20). One more step gives (12, 6, 32). |
| positivelimit | Two exchanges add (32768, 5). Starting at −1, the first counter reaches 2⁶³ − 1 after 2⁴⁸ pairs. |
| negativelimit | Two reflections and a shift add 32768 per period. The last reflection maps 2⁶³ − 73 to −2⁶³. |
| doublepost | Each period adds 5 to x and 4x + 36 to y. The successive y increments start at 12 and rise by 20. The remaining step adds (7, −2). |
| delayedtotal | Each pair adds (−3, x + 11, y + 1). Summing successive differences gives linear, quadratic and cubic terms before one final step. |
| longreset | A period preserves x and y, sets z to −3 and adds the old z plus 4 to w. The first gain is 23 and later gains are 1. Two residual steps subtract 1 from w. |
| cascade | Each period shifts old values down one slot and adds them to the original vector. Sixteen signed adjustments sum to −8 at the first slot. |

For the cascade, an initial value k slots earlier contributes once for each choice of k periods in which to move. After q periods the factor is C(q, k). An adjustment reaching slot i, numbered from zero, needs one posting and i moves, giving −8 C(q, i + 1). This bounds growth by degree 16.

The independent check powers homogeneous integer matrices and compares short trajectories with literal steps. It bounds each intermediate dot product by the sum of absolute products, including during the residual steps.
