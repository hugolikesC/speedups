# One formula, four ways to add it

Pass a short sum and its integer parameters to `sum_formula`. The reader checks the expression and selects an exact calculation. It never executes the string. It reads the formula again on every call.

```python
from speedups.formula import sum_formula

# The same order can cross a price threshold or require another box.
price = "sum(x*x if x<cut else x+2 for x in range(n))"
packs = "sum(((items+x+box-1)//box)*(price+rise*x) for x in range(n))"
assert sum_formula(price, dict(n=5, cut=3)) == 16
assert sum_formula(packs, dict(n=5, items=9, box=5, price=10, rise=2)) == 188

# Compare two pack counts or vary two choices independently.
ahead = "sum(1 for x in range(n) if x//2 > (x-1)//2)"
kits = "sum(x*y for x in range(n) for y in range(h) if x+y <= limit)"
assert sum_formula(ahead, dict(n=10**15)) == 5*10**14
assert sum_formula(kits, dict(n=8, h=8, limit=7)) == 126
```

In the first example, x from 0 through 4 gives charges 0, 1, 4, 5 and 6. In the second, the orders need 2, 2, 3, 3 and 3 boxes at increasing prices. The third counts every even tick. The last gives a kit with x small and y large items a weight of xy, the number of pairs with one of each.

## Choose an input

| Your calculation | Shape to write | A more specific option |
| --- | --- | --- |
| A price changes with position | `sum(P if TEST else Q for x in range(n))` | [Piecewise sums](conditional.md) |
| A whole quantity changes over a sequence | `sum(P for x in range(n))` | [Rounded totals](rounded.md) |
| A comparison selects a charge | `sum(P for x in range(n) if LEFT > RIGHT)` | [Paired schedules](paired.md) |
| A region limits two integer choices | `sum(P for x in range(n) for y in range(h) if TEST)` | [Grid totals](grid.md) |

P and Q stand for arithmetic in the indicated variables. The method returns a single exact integer. If you already have the coefficients and limits, the specific functions skip the work of reading the formula.

## What the reader accepts

- Pass a plain single-line ASCII string of 1 to 1,024 characters. Use ordinary spaces. Pass a plain dictionary containing exactly the external names, including n and, for grids, h. Each dimension is from zero through 10¹⁵. All values must be plain integers with magnitude at most 10¹⁵. Booleans are rejected.
- Use 1 to 64 parameters. Each name starts with an ASCII letter, is at most 64 characters and otherwise uses letters, digits and underscores. Keywords, x, y, sum and range are reserved. Decimal literals have the same magnitude limit as parameters. Use no leading zeros on a multi-digit literal.
- Each charge can use addition, subtraction, multiplication, unary signs, parentheses and literal powers two and three. Polynomial products have total degree at most three. Intermediate coefficients must fit within ±10⁶⁰ and the final coefficients of a charge within ±10⁶. These bounds also apply to unused branches. The parser limits arithmetic to 320 visits to expression nodes and depth 32.
- In one dimension, `x` starts at zero. You can use one optional filter or one conditional expression with two charges. A filter charges zero where it fails. Compare two polynomials in x with a difference of degree at most two and coefficients of magnitude at most 10³⁰. The charges on this route can use x only.
- To use a whole quantity, write a linear expression in x divided down with `//` by a positive integer literal or parameter. The numerator's slope and intercept must fit within ±10¹⁵. Rounding always goes toward negative infinity. A charge can contain the same rounded line multiple times. Enclose the floor in parentheses when multiplying it.
- To branch on two rounded quantities, compare the two floors directly. The charges may use x and the left floor. Repeated floors must reduce to the same slope, intercept and divisor as the left floor. Single comparisons support `<`, `<=`, `==`, `!=`, `>=` and `>`.
- A grid may have one filter after both ranges. Join separate linear comparisons with `and`. Each comparison gives a linear inequality after moving terms to the other side. Equality uses two inequalities, and a strict inequality moves the integer bound by one. A grid can have up to 48 resulting inequalities with the [grid input limits](grid.md). The grid route excludes `!=`, `or` and rounded quantities.
- Use exactly the range syntax shown. Calls other than the outer sum and ranges, nested branches, chained comparisons, indexing, floating-point operations and arbitrary Python statements are outside this language. Unsupported formulas raise an exception. No Python execution fallback is used.

## Independent checking

```python
from speedups.accelerator import Accelerator

engine = Accelerator(verify=True)
assert engine.sum_formula(kits, dict(n=8, h=8, limit=7)) == 126
```

The default method reads a common subset directly and defers other inputs to a syntax-tree reader. The `direct` strategy uses the reference reader and independent arithmetic. Verification with the default strategy checks both the translated request and the answer. The `reuse` strategy uses the same first-call path here.

See the [reader comparison](../benchmarks/accelerator/formula-sums/RESULTS.md) for time spent translating formulas. The [complete calculation study](../benchmarks/accelerator/formula-sums/interface/RESULTS.md) includes validation, loops and separate process launches. A tiny loop often finishes sooner.
