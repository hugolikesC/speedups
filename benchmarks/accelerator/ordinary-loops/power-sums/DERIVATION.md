# Summing shifted powers over a rectangle

Consider the sum of squared timing errors on a sweep starting at tick `a`. For `n` consecutive readings with offset `b`, the charge at position `x` is

~~~text
(a + x - b)² = x² + 2(a - b)x + (a - b)².
~~~

At a large absolute position, the constant term alone can exceed a million. The existing formula interface limits its coefficients to that size. The new calculation applies to the checked Python loop and leaves those formula limits alone. The [timing example](applications/D/workload.py) and its [separate reference](applications/D/specialist.py) illustrate this problem.

## Change coordinates once

A Python range with `n` elements visits `a + sx` at positions `x = 0, …, n - 1`. Take the signed step `s` from the validated range. An independent sum may also enumerate the same points from the low end. For an ordered counter the original direction must stay paired with the visit number. The existing loop planner makes that distinction. When a second axis is present, check that it has a fixed range independent of the first axis before doing anything with the rectangle.

After substituting the origins, steps, temporary variables and scalar arguments, expand the charge into terms of the form `c x^i y^j`. For a single range use one row with `y = 0` and exponent zero. Adding expressions combines coefficients with matching exponents. Multiplying adds their exponents and multiplies their coefficients. Squaring and cubing repeat that operation. Remove zero coefficients. These identities hold over exact integers, including negative coordinates and signed charges.

The new path checks every operator. A comparison, floor division, remainder, filtering condition or call inside a charge rules it out. The original reader can still handle some of those. A pure expression can have a total degree up to 12. There are at most `1 + 2 + … + 13 = 91` exponent pairs at that degree. The implementation checks intermediate degrees and bounds each stored coefficient to 2,048 bits in magnitude. A product that crosses the degree limit may be rejected even if a later operation would cancel it. No cancellation is required for correctness.

## Sum the monomials

Write `S(p,n)` for the sum of `x^p` over `0 <= x < n` with `x^0 = 1`. Then `S(0,n) = n`. For a positive exponent `p`, sum the differences of consecutive powers of exponent `p + 1`. Every interior value cancels, leaving `n^(p+1)`. The binomial expansion gives

~~~text
n^(p+1) = (p+1) S(p,n) + sum(C(p+1,k) S(k,n), k = 0 … p-1).
~~~

This determines the next sum from the previous ones. The division by `p+1` is exact by the identity. An independent rectangle factors term by term, so the answer before any initial balance is

~~~text
sum(c S(i,n) S(j,h) for each term (i,j,c)).
~~~

An empty axis contributes zero. The loop engine adds the initial balance once, including when the rectangle is empty. At fixed degree the number of arithmetic operations is bounded independently of the number of positions. The time per operation still depends on integer sizes. Parsing and checking the function also cost time.

## A second way to check

For an integer polynomial `f` of degree at most 12, form a table of its values at the first 13 positions. If the range is shorter, take only its actual positions. Repeatedly subtract neighbouring entries. The first number in row `k` is the forward difference of order `k` at zero. Newton's interpolation identity expresses `f(x)` as a sum of those first numbers times `C(x,k)`. The latter sums to `C(n,k+1)` by Pascal's identity. Terms with `k >= n` contribute nothing.

In verification mode the code walks the checked arithmetic expression at those positions, without consulting the expanded coefficient list. For a grid it sums each sampled row, then applies the same procedure to the row totals. A grid therefore needs at most 169 samples. This checks the expansion and power recurrence against a different calculation. Both paths still depend on recognising the right source expression, binding the arguments and constructing the ranges. That is why the study also executes ordinary functions on manageable inputs and uses independently written specialists on the large ones.
