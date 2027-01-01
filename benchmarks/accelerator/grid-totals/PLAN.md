# Exact totals inside a clipped rectangle

A plan consists of two integer choices. Each choice has a range and several shared limits cut across those ranges. The output is a total score across the allowed choices. Once the limits and weights are known, how much work can be avoided **on the first call**?

For integer coordinates `0 <= x < width` and `0 <= y < height`, retain a point exactly when every rule `u*x + v*y <= w` holds. Sum a cubic in x and y at the retained points, with coefficients in this order.

```
1  x  y  x²  xy  y²  x³  x²y  xy²  y³
```

The two dimensions are between zero and 10¹⁵ inclusive. Allow zero to 48 constraints with signed integer coefficients, including repeated, constant and contradictory limits. Magnitudes are bounded by 10¹⁵ for u and v, 10³⁰ for w, and one million for each weight. This is a finite two-dimensional problem with linear inequalities. Holes, unions and nonlinear frontiers are outside this test.

## Why few edges can replace many points

First restrict the range of x using all rules with v equal to zero. Each remaining positive v gives an upper bound U of the form (w − ux)/v. A negative v gives a lower bound. Use L = (ux − w − 1)/(−v) so the last **excluded** integer below the feasible column is floor(L). This identity depends on the numerator being integral. The rectangle adds U = height − 1 and L = −1.

The smallest upper edge and the largest lower edge determine the column. The order of any two lines changes at most once. Locate all crossings exactly, including adjacent integers, then select the two active edges between consecutive cuts. This direct construction provides a reference. A faster method can discard redundant edges or avoid building the full partition.

Where U is greater than L, the column total is the difference of a [discrete antiderivative](../lattice-sums/geometry.py) evaluated at their floors, divided by 12. Even if the gap is a small fraction, this formula returns zero on empty columns. Where U is at most L, the column is empty. Each fixed pair of edges can therefore be summed using [fourth-degree totals on a single rounded line](../lattice-sums/quartic/RESULTS.md). Tiny strips and isolated points need no floating-point tolerance.

## Protocol before timing

1. Compare 24 methods on the [first 24 applications](applications). Select only from those returning plain, exact integers on all checks. Use 24 further applications with more limits and at least one reduced denominator above one million. Keep the selection tied to the first set even if another method wins on the second set.
2. Check loops and the arithmetic against independent point enumeration on small rectangles. Check larger totals by rational crossings and independent polynomial interpolation, plus closed forms and identities. Include zeros, signs, parallel constraints, narrow strips and lower-dimensional regions. Exclude incorrect candidates and disclose any corrections to controls.
3. Use 3 × 4, 640 × 480 and 10¹⁵ × (10¹⁵ − 37) inputs for each application. Use seeds 1247501 and 6454001 plus the zero-based application index for the two groups. The ordinary control is each application's loop. Include a stronger general control that jumps directly to both bounds and sums each column algebraically. Time both controls at the two smaller sizes. Also use the all-crossings construction and shortcuts designed for individual applications at every size.
4. Time a single calculation with already validated integers and tuples. No preparatory work specific to the input is allowed outside the clock. Exclude generation, imports and answer checking. Check every timed output. Use seven shuffled blocks per job on CPython 3.13, then reverse job and method orders for CPython 3.15. Select by the lowest total of 72 per-job medians on the first group in pass one, breaking ties in the published method order.
5. For a public function, require at least 10× over ordinary loops and at least 2× over column arithmetic across the 24 additional 640 × 480 jobs in each pass. Compare sums of per-job medians at each size. Report the specialists, the initial construction, individual losses and both passes. Measure program startup separately before recommending the method for fresh commands.
