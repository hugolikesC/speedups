# Integer charges for up to sixteen positions

The evaluator accepts validated, immutable cost trees. An empty range costs zero. One position needs only the constant term of each visited quadratic. For two positions, test the constant and the sum of all three coefficients. If both select the same branch, continue through that branch once. Otherwise evaluate each selected arm at its own position. A factor of x cancels the first charge and leaves the second unchanged.

Addition, subtraction and constant scaling distribute over totals. Longer ranges advance quadratic tests by finite differences. Nested conditions and general products can still require repeated point evaluations. No index or results survive a call.

Run `python3 -IBS -bb check.py` for 3,689 comparisons with direct arithmetic.
