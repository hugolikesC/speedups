# Exact totals when the price changes partway through a run

A sequence of orders has different charges for different volumes. At index x the price might depend on whether a quadratic expression is negative, positive or exactly zero. An ordinary loop checks the condition at each step. To compute just the final bill, we can instead find every transition, then sum an ordinary polynomial on each interval. No estimated roots or floating-point totals are needed.

[Short report](SUMMARY.md) · [Results](RESULTS.md) · [Read and validate a formula](../conditional-sums/RESULTS.md) · [Python interface](../../../docs/conditional.md)

[Speedups Curve](command/README.md) reads one tree in a new native process and prints the exact sum. See the [launch comparison](command/RESULTS.md) with 96 jobs per pass.

[Short inputs](short/README.md) tests 24 specialized approaches for lengths up to sixteen against the published kernel.

[Overlapping rates](overlap/README.md) counts how often two prices change together. It includes direct loops, 24 tailored formulas and the cost of checking for this shape on other inputs.

## Inputs

Use an integer n from zero through 10¹⁵. Each index from zero through n−1 contributes one signed integer. A leaf is the string `"x"` for the index, or an integer of magnitude up to one million. Use triples `(op, left, right)` for addition, subtraction or multiplication. Use `("if", comparison, a, b, c, yes, no)` for a conditional. It compares a·x² + b·x + c with zero using one of the six ordinary integer comparisons. Each coefficient has magnitude at most 10³⁰. Take the indicated branch. The tree has at most 95 nodes, depth 24 and degree eight. Multiplication adds degrees. All other nodes take the larger degree of their children.

For example, `("if", "<", 0, 1, -10, ("*", 2, "x"), 25)` charges twice the index below ten and 25 above that threshold or at it. At n = 12 the sum is 140. Conditions may occur inside products. Two adjacent integral roots can matter at very large indices.

The [reference](model.py) uses the first difference of a quadratic to split the domain into monotone sections. On each section two binary searches locate the sign changes and isolate any exact zeros. Between consecutive cuts the result is a polynomial of degree at most eight. Its first nine values suffice to sum any length with integer forward differences. A shorter interval only needs its actual values.

## Comparison fixed in advance

Run 24 general methods on 24 familiar applications at lengths 4, 256, 100,000 and 10¹⁵. Use three shuffled blocks on CPython 3.13. Select the lowest two sums of the 96 job medians and break ties alphabetically. Publish the ranking and a fingerprint of the 24 reserved applications before opening those applications. Check the general implementations against the [reference and a direct interpreter](check.py).

Use new seeds on familiar applications and compare separately on the reserved set. Test lengths 8, 4,096, 200,000 and 10¹⁵. A and B are the finalists. M is the independent reference. D runs the application’s own direct Python loop except at 10¹⁵. X uses a tailored formula only on familiar applications. Include planning and arithmetic in each call, starting with validated input in memory. Exclude imports, input generation and checking answers. No persistent index is allowed.

Use five interleaved blocks for each job, first on CPython 3.13 then 3.15 with both orders reversed. The comparison has 8,160 calls plus the 6,912 development calls. Use one Apple Silicon Mac. For each scale and rival separately require at least twofold improvement in the sum of medians in each pass and no loss over 10% on any of the 24 jobs. The [collection scripts](screen.py) and [confirmation order](confirm.py) fix seeds and methods. Recompute any size claims from the measured jobs only.
