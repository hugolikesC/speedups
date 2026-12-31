# Checking the spacing of print head positions

A printer places calibration marks one millimetre apart along a strip. The test asks how far each pair of marks departs from its intended spacing. Mark k has a predicted position error of a times k plus b times k squared, in nanometres. The seed sets a signed pitch error and a signed curvature coefficient. A constant shift of the whole strip cancels from every spacing.

For each later mark i, the inner loop visits earlier marks j from zero through i minus one. Subtracting the two position errors gives (i − j)(a + b(i + j)). The score sums squared spacing errors in square nanometres. Fewer than two marks give zero.

This synthetic model ignores vibration, noise and reversals. Very large strip lengths test integer arithmetic beyond the physical travel of a printer.
