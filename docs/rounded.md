# Sum a charge that rounds to whole units

Use this method when an order size changes by a fixed amount, an intermediate quantity rounds down and you need the total charge. Adding one less than a positive divisor before rounding down also handles rounding up. The method returns an exact Python integer without building the list of charges. It needs no saved answers or training run.

## A price per box that changes with each order

The five orders contain 9, 10, 11, 12 and 13 items. Five fit in a box. The prices per box are 10, 12, 14, 16 and 18. Rounding each order up separately gives 2, 2, 3, 3 and 3 boxes. The total is 188.

```python
from speedups.accelerator import Accelerator

engine = Accelerator()
source = "sum(((items+x+box-1)//box)*(price+rise*x) for x in range(n))"
data = dict(n=5, items=9, box=5, price=10, rise=2)
assert engine.rounded_query(source, data) == 188
```

When your program already knows the formula, pass the four integers and the weights directly. In the example the box count is `(x+13)//5`. The charge is ten times that value plus twice the index times that value.

```python
weights = (0, 0, 10, 0, 2, 0, 0, 0, 0, 0)
assert engine.rounded_sum(5, 1, 13, 5, weights) == 188
```

Both functions are also available from `speedups.rounded`. A call to `Accelerator(verify=True)` checks the result with a separate calculation using binomial interpolation. The direct strategy uses that calculation even for very long inputs. No strategy enumerates all positions for verification.

## The typed calculation

For each integer x in `range(n)`, set `y = (a*x+b)//d`. The operation `rounded_sum(n, a, b, d, coefficients)` sums a polynomial in x and y over those positions. The coefficient order matters.

| Tuple position | Term |
| ---: | --- |
| 0 | Constant |
| 1 | x |
| 2 | y |
| 3 | x² |
| 4 | x·y |
| 5 | y² |
| 6 | x³ |
| 7 | x²·y |
| 8 | x·y² |
| 9 | y³ |

Use plain integers. The length n ranges from zero to 10¹⁵. The signed parameters a and b have magnitude at most 10¹⁵. The positive divisor d is at most 10¹⁵. Supply exactly ten weights in a plain tuple. Each weight has magnitude at most one million. Negative quotients round down, as in Python. Zero length still checks all arguments.

## The formula reader

Supply a plain string of at most 1,024 ASCII characters and a plain dictionary with one through 64 named integer parameters, including n. Use the single generator `sum(expression for x in range(n))`. The reader parses a restricted syntax as data. It never runs the supplied expression. Only ordinary spaces are accepted as whitespace.

- Use plain ASCII identifiers beginning with a letter. Reserve x for the index and n for the range length. Every parameter must be used. Built-in names and keywords are unavailable.
- Use unsigned decimal literals without separators or leading zeros. Unary plus or minus can change the sign. Literal and parameter magnitudes are bounded by 10¹⁵.
- Combine terms using parentheses, addition, subtraction, multiplication or powers with a literal exponent from zero through three. Intermediate polynomials have degree at most three and coefficient magnitudes at most 10⁶⁰. The final ten coefficients must meet the typed limits.
- Include at least one `//` with an affine numerator and a positive constant denominator after substituting parameters and collecting terms. No nested floor divisions. Repeated occurrences must describe the same rational slope and intercept. For example, `(a*x+b)//d` and `(2*b+x*2*a)//(2*d)` can coexist if each meets the bounds.
- Keep the expression within depth 24 and 191 expression nodes. No filters, additional generators, attribute access, indexing, strings, floating-point numbers or other function calls.

An invalid input raises `ValueError` or `TypeError`. There is no automatic execution fallback. For a plain Python loop with just a few positions, keep the loop. For rates that depend on the position or the rounded quantity, see [tiered charges](tiered.md). For changes based on position alone, see [conditional sums](conditional.md).

## Reading short formulas

Version 0.30.0 can collect coefficients directly from an ordinary `sum(... for x in range(n))`. It keeps the full syntax reader available for other accepted forms, including parentheses surrounding the entire sum. Neither reader executes the input. All checks apply even when n is zero.

In the [first-answer comparison](../benchmarks/accelerator/rounded/interface/readers/launch/RESULTS.md), the previous version took 2.29× and 2.38× as long for 48 formulas with imports already paid. At launch with an empty bytecode directory that became 1.76× and 1.14×. With prepared bytecode it became 1.25× and 1.09×. On 24 fallback controls the extra attempt added 15–17% on average in memory. Use the tuple form when the ten weights are already available.

## Where the time goes

The [calculation study](../benchmarks/accelerator/rounded/RESULTS.md) compared 24 general methods with ordinary loops and specialized formulas. On the 24 transfer applications at 200,000 positions, loops took 4,220 and 4,055 times as long as the selected calculation. Tailored formulas beat it in most comparisons. The [checked interface study](../benchmarks/accelerator/rounded/interface/RESULTS.md) includes parameter conversion, parsing and separate launch measurements. Both studies used synthetic workloads on one Apple Silicon Mac.

[Installation](first-install.md) · [Derivation](../benchmarks/accelerator/rounded/README.md) · [Source](../speedups/rounded.py)
