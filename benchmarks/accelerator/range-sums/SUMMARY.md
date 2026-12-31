# Summing a stepped panel without counting every piece

A [quilt panel](new/AE/README.md) has one rectangle in its first row, two in its second, and so on. The pieces get taller down the panel and wider along each row. A seam adds material along all four edges. The question is how much fabric the cuts cover in total. For 2,400 rows, the [direct loop](new/AE/workload.py) handles 2,881,200 pieces. It already factors out the calculations shared within a row. It still needs to add an area for every rectangle.

The selected solver returned the same integer in 6.5 microseconds on the first pass. The loop took 120.8 milliseconds. On the second pass the solver took 10.3 microseconds and the loop took 109.7 milliseconds. This example was one of 24 reserved applications. The combined result is less extreme. At the large scale, sums of job medians fell from 3.204 seconds to 0.432 milliseconds and from 2.897 seconds to 0.395 milliseconds. The ratios were 7,418× and 7,342×. Every large case favored the solver on both passes.

## Where the work went

Write the area as a polynomial in the row and column numbers. For a fixed row, summing the constant term only requires the number of columns. Summing the term in the column number requires a triangular number. Substitute the width of the row, which itself depends on the row number. The result is another polynomial. A second summation gives the whole area.

The [algorithm](python/AS/README.md) applies the same reasoning to longer formulas and more dimensions. The sum of a power over a zero-based range is a polynomial in its stop. Each elimination increases the degree by at most one. Nonnegative affine stops preserve that property when substituted. The implementation packs exponents into integers and keeps a common denominator until the final division. Every answer is exact. This depends on knowing the rule for every term. A few matching samples cannot establish that an arbitrary loop has this structure.

## How strong is the comparison?

A [screen](CHOICES.md) ranked 24 general implementations on 24 familiar examples using 6,912 calls. The first two were separated by about 0.4%. We recorded the ranking and a [fingerprint](RESERVED.txt) before opening a further 24 programs. The two finalists use similar arithmetic. Against the second finalist, the selected method achieved ratios of just 1.003× and 1.074× on the large reserved jobs. It lost 15 and 11 individual comparisons. Against the independent rational method the ratios were 10.91× and 12.06×. The handwritten formulas on familiar applications beat the general method on every large job.

The [two passes](RESULTS.md) ran on one Apple Silicon Mac using CPython 3.13.18 and 3.15.3. The second pass reversed both orders. Each job used five interleaved calls per method. All 8,160 answers agreed. The [additional checks](differential.py) compared 12,000 generated instances, including 2,833 small enough to enumerate directly. They also covered empty ranges and exact cancellation. The clock includes arithmetic setup from an immutable expression and bounds already in memory. Imports, parsing source text, validation and checking the answer are outside this measurement.

## When to use it

At the middle scale, direct loops took 72.24× and 73.92× as long in total. At an outer size of four, they beat the solver in every reserved comparison. At one trillion the average of the solver’s 24 job medians was 10.98 and 9.93 microseconds. We did not run the literal loops at that size. There is no measured speed ratio against them there.

Use the [public interface](../../../docs/range-sums.md) for a single total over nested integer ranges. It reads a restricted comprehension and checks its domain. A fresh Python process also pays for interpreter startup and imports. The [command experiment](COMMANDS.md) includes those costs. Prefer a known short formula if one is available, and keep a direct loop for small cases or whenever each intermediate position is itself needed.
