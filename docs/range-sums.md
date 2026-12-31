# Sum a nested range without visiting every position

Suppose a recording has n equal blocks. You want the total time it would take to audition every contiguous segment, allowing a short pause after each segment. There are n possible end positions. For each end, every start from zero through that end is valid. With one trillion blocks there are 500,000,000,000,500,000,000,000 segments.

```python
from math import comb
from speedups.accelerator import Accelerator

engine = Accelerator()
formula = "sum((end - start + 1)*seconds + pause for end in range(n) for start in range(end+1))"
n = 10**12
total = engine.range_sum(formula, {"n": n, "seconds": 6, "pause": 3})
assert total == 6*comb(n+2, 3) + 3*comb(n+1, 2)
```

Each segment takes six seconds per block and the three-second pause. The formula on the last line is an independent check specific to this example. A direct formula is a good choice if you already know it. The general method has to read your expression and derive a calculation first. It can lose to direct loops at small sizes. The count of segments does not tell you how much faster a program will be.

## When the method applies

Use this for one exact total of a polynomial over zero-based ranges. A stop can depend on several earlier indices. For example, the following asks how much material is needed across a family of stepped layouts, with one position in the first row and two more positions in each subsequent row.

```python
source = "sum((row + col + 1)*unit for row in range(n) for col in range(2*row + 1))"
assert engine.range_sum(source, {"n": 3, "unit": 4}) == 4 * sum(
    row + col + 1 for row in range(3) for col in range(2*row + 1)
)
```

The [reader](../speedups/range_sum.py) accepts a restricted expression as data. It never calls your functions or runs the source. There is no sampling, previous run, compiler or saved index. Use the standalone function with `from speedups.range_sum import range_sum` if you only need this operation.

* Pass one printable ASCII line up to 1,024 characters, without a comment. Write `sum(expression for name in range(stop) ...)` with one to five ordinary loops. Use unique ASCII identifiers beginning with letters. No index name may shadow a parameter, `sum` or `range`.
* Supply all and only the referenced parameters in a plain dictionary, with at most 64 names and plain integer values. Booleans, floats, subclasses and missing names are rejected.
* Each range starts at zero, advances by one and excludes the stop. A stop can use a nonnegative integer, parameter or earlier index. Combine these with addition and left multiplication by an integer or parameter from zero to eight. The expanded coefficient of any index is at most eight. The constant offset and each literal or parameter used in a stop must lie between zero and 10¹⁵. A zero stop is valid.
* The summed expression may contain indices, integer literals, parameters, negative integer literals and parentheses with `+`, `-` and `*`. Literal and parameter magnitudes in the expression are at most one million. Each index has degree one. Multiplication adds degrees. Addition and subtraction take the higher degree, even if terms cancel. The degree plus the loop count cannot exceed ten. Allow at most 63 expression nodes and depth 24 in the expression or any stop.
* The method returns one plain Python integer. It rejects filters, array reads, arbitrary calls, early exits, division and powers. There is no automatic fallback that executes the text.

## Why it works

Expand the formula into powers of the indices. The sum of consecutive integer powers is a polynomial in the exclusive stop. Substitute each stop while eliminating loops from inside to outside. Each elimination increases total degree by at most one, which is why the degree budget includes the number of loops. The [main method](../speedups/_power_sums.py) keeps integer coefficients and a common denominator. The size of the integers still affects the work.

The usual `auto` and `reuse` strategies prepare everything inside that call. With `strategy="direct"` the accelerator uses an independent [rational calculation](../speedups/_range_check.py). With `verify=True` the automatic path compares both exact arithmetic methods using the same reader. The tests also compare small examples to ordinary Python loops. See the [development comparison](../benchmarks/accelerator/range-sums/CHOICES.md) and [reproducible differential checks](../benchmarks/accelerator/range-sums/differential.py).

## Does it pay from a new process?

The [3,600-launch test](../benchmarks/accelerator/range-sums/LAUNCH.md) found 5.36× and 4.25× gains in total over direct generator expressions for 24 examples with at least 2.5 million terms. The solver won all 24 on both passes. At 25,000 terms the direct methods finished sooner in total. Handwritten formulas beat the general solver on 19 of the 24 large tasks in both passes. Across the trillion-size jobs, the mean of the solver’s 24 command medians was 47.29 and 45.77 ms. The timer included startup, loading the input, parsing, validation and exit.

The [arithmetic experiment](../benchmarks/accelerator/range-sums/RESULTS.md) used different applications with the expression already parsed. Both studies were on one Apple Silicon Mac. If your application starts a new interpreter, use the complete command results for planning.
