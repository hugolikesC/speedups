# Reduce setup without changing the loop

The first implementation recognised 23 of the 24 independent medium and large functions. The remaining implementation uses a descending range whose high starting position produces an oversized constant after substitution. The fallback was correct. Keep it in the [first comparison](../PLAN.md).

Test two changes together. Use Python's built-in syntax nodes and a short restricted walker to avoid importing the full syntax utility module during ordinary recognition. For a decreasing range, start from the last visited integer and sum towards the first. This reversal is allowed only for exact integer additions with independent terms and no observable side effects. Check the same source and running code as before. Use the ordinary function for unsupported cases. Keep the limits on expression size, degree, division and magnitudes.

## Separate tuning from the next test

- Verify all 48 earlier functions, the compatibility cases, invalid combinations of arguments, empty inner ranges and signed steps. Check that the branch with invalid input still runs the original function including any exception or side effect.
- On the 24 previous independent examples at the two larger sizes, compare the complete first wrapper against the first implementation. Include the ordinary program in the comparison. Mark these as development data for the new changes.
- Use 24 more independently written functions for the final test. Keep them separate until the candidate is fixed. For each use eight, 200,000 or one million iterations, or a grid of 3 × 4, 640 × 480 or 1,600 × 1,200. Include all results, including fallbacks, and show how many of the 24 used shortcuts.
- Use the same [launch protocol](../PLAN.md) with three shuffled replicates, two Python versions, reversed order, separate prepared and empty bytecode comparisons and one ordinary function loaded on both sides. Charge for reading the file, checking the code and computing the result whenever the wrapper is created. Check every output. The timing boundary for an in-memory first call assumes imported accelerator modules. Keep setup and reuse distinct.
- The recommendation for an input size still requires a ratio of at least 1.10× in all four launch comparisons against the plain function. A better median on one command is insufficient. Keep any individual losses and the absolute times. Report the costs on tiny inputs even if no shortcut is taken.
