# Add up rounded costs without visiting every position

[Timings](RESULTS.md) · [Short report](SUMMARY.md) · [Decision rule](PLAN.md) · [Winning implementation](methods/CR/candidate.py) · [Independent check](model.py)

A supplier delivers 9, 10, 11, 12 and 13 items in five separate orders. A box fits five items. The price per box starts at 10 and rises by two per order. Rounding up the number of boxes gives 2, 2, 3, 3 and 3, so the cost is 188. If order sizes increase by one, the box count on order x is the floor of (x + 13) / 5. Its charge is the box count times (10 + 2x). One formula describes the cost even for a very large number of orders.

## The supported sum

For x from zero through n−1, let y be the floor of (a·x + b) / d. Return one exact integer, the sum of a weight over all x. Ten coefficients multiply these monomials in order.

```text
1    x    y    x²    xy    y²    x³    x²y    xy²    y³
```

All parameters use plain integers. Length n is in 0 through 10¹⁵. Slope numerator a and intercept b are signed with magnitude at most 10¹⁵. The denominator d is positive and at most 10¹⁵. Each coefficient has magnitude at most one million. Signed division rounds down. Use only the five arguments shown in the example. The research methods assume validated input.

```python
from candidate import solve  # from methods/CR

assert solve(5, 1, 13, 5, (0, 0, 10, 0, 2, 0, 0, 0, 0, 0)) == 188
```

## Why one calculation can replace a long loop

Write a = u·d + r and b = v·d + s, with 0 ≤ r,s < d. Then y = u·x + v + z where z is the floor of (r·x + s) / d. If r exceeds half the denominator, reflect the line and negate coefficients of odd powers of y. This uses the exact identity −floor(w/d) = floor((d−1−w)/d) for integer w.

For the normalized line, the final residual height h is its maximum. First evaluate the weight as if every residual were h. The sum along this upper edge is an ordinary polynomial sum. For each level t from zero through h−1, subtract the first difference in the weight between levels t and t+1 on the prefix of columns below that level. Each prefix ends at the first x for which r·x+s ≥ d·(t+1). Its length is

```text
L(t) = floor((d·t + d − s + r − 1) / r).
```

There is no such step when h is zero. Taking a difference lowers the degree by one. Summing over the prefix restores at most one degree. Thus the whole correction is another cubic total with t and L in place of x and y. Compute it as one smaller problem. In the higher-degree route the denominator falls by at least half on every continuing step. The linear route uses ordinary quotient and remainder steps. The number of reductions is logarithmic in the denominator. Integer operations still depend on the size of their operands.

The selected algorithm scales quadratic or cubic coefficients by two or six to keep the recurrence integral. In the cubic case, the division by two in the update of j is exact. Modulo two the numerator is B + E − C because u·(1−u) is even. The initial scaling makes that combination even, reflection preserves its parity, and the next combination equals −2·(D + v·F). See the [independent interpolation approach](model.py) for a different way to carry the coefficients.

## Reproduce the study

In this directory with a trusted checkout and Python 3.10 or newer, run

```sh
python3 -IBS -bb check.py
python3 -IBS -bb appcheck.py
python3 -IBS -bb audit.py verify
```

Use an empty destination for fresh timings. The original runs used CPython 3.13 in pass one and 3.15 in pass two. To repeat with the interpreter on your path, run

```sh
work=$(mktemp -d)
for turn in 1 2; do
    for group in applications transfer; do
        python3 -IBS -bb measure.py "$group" --turn "$turn" --dest "$work/$group-$turn.jsonl"
    done
done
```

The [published plan](https://github.com/hugolikesC/speedups/commit/875297bf0d982b1e232774cad1a0d34ec79e9159) predates recording. [AS](methods/AS/README.md) finished close to CR, within one percent of its total across the first transfer pass. The large ratio against a loop comes mainly from the mathematical reduction. Tailored algorithms can make the same reduction even cheaper. These are synthetic applications on one computer. No installation, expression parsing, import or process launch is timed here.
