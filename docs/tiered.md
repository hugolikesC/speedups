# Change a rate by date or whole units

Suppose orders grow from 9 to 13 items and boxes hold five items. The first two orders cost 10 per box. Later orders cost 12 per box. Any order needing at least three boxes also has a flat fee of five.

```python
from speedups.tiered import tiered_sum

rate = ("if", "x", "<", 0, 1, -2, 10, 12)
fee = ("if", "y", ">=", 0, 1, -3, 5, 0)
bill = ("+", ("*", rate, "y"), fee)
assert tiered_sum(5, 1, 13, 5, bill) == 163
```

Here x starts at zero. Adding four before dividing by five rounds the item count up to whole boxes, so y takes the values 2, 2, 3, 3 and 3. The bills are 20, 20, 41, 41 and 41.

## Write a rule

The function `tiered_sum(n, a, b, d, expr)` returns one exact integer total. For every position x in `range(n)`, set `y = (a*x+b)//d`. A negative quotient rounds down. A zero or negative slope is allowed. Supply an expression built from the following forms.

| Form | Meaning |
| --- | --- |
| `"x"` or `"y"` | Position or rounded quantity |
| Integer | Constant weight |
| `("+", p, q)`, `("-", p, q)`, `("*", p, q)` | Sum, difference or product |
| `("if", var, rel, u, v, w, yes, no)` | Choose the first result if u·t²+v·t+w compares to zero by rel. Otherwise choose the second result. Use t from var. |

The variable must be `"x"` or `"y"`. Use one of `"<"`, `"<="`, `"=="`, `"!="`, `">="` or `">"`. For instance, to charge seven units whenever the rounded quantity equals 50, use `("if", "y", "==", 0, 1, -50, 7, 0)`. The selected quantity may occupy several positions or be skipped completely.

Use `Accelerator().tiered_sum` with the same arguments to combine this operation with the others. For a second calculation using independent searches and interpolation, set `verify=True`. With `strategy="direct"` the checker alone handles the request. All modes validate the full expression, even when the length is zero.

## Bounds

- Use plain integers, strings and tuples. The length ranges from zero to 10¹⁵. Both a and b have magnitude at most 10¹⁵, and d is positive and at most 10¹⁵.
- Constant leaves have magnitude at most 10,000. Test coefficients u, v and w have magnitude at most 10³⁰.
- Allow 79 nodes and 18 levels. A branch counts as one node plus both outcomes. The variable and coefficients of its test are part of that one node.
- Total degree is at most three. Degrees add in a product. A sum, difference or branch takes the maximum of its two children. Test coefficients do not contribute to the degree. The limits include every inactive branch.

Invalid data raises `ValueError` or `TypeError`. No formula code is executed.

## When it helps

The method finds where tests can change. It handles equality at an isolated position, whole plateaus, skipped levels and decreasing quantities. On each remaining interval the rate is a cubic. Summing the change at a boundary avoids summing both neighboring intervals from scratch. No prior query or saved index is needed.

On 24 signed applications at 200,000 positions, [the checked function](../benchmarks/accelerator/blended/interface/RESULTS.md) took about 30–40 microseconds in a running interpreter. Ordinary loops took about 26–31 milliseconds. At a million positions the fresh-launch advantage ranged from 2.37× to 3.78× on one Apple Silicon Mac. These comparisons include imports and JSON input for the launches. They exclude installation. Keep a short loop for a handful of positions. A good [application-specific calculation](../benchmarks/accelerator/blended/RESULTS.md) can also be faster.

[Install](first-install.md) · [Rounded sums without conditions](rounded.md) · [Conditions on position only](conditional.md) · [Source](../speedups/tiered.py)
