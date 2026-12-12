# Exact answers from bounded arithmetic

A probe may return a proved answer or `None`. The latter asks `resolve` to run a complete algorithm on the original data. Both `False` and `0` are answers. The caller supplies a correct probe and fallback for the same question. There is no cache or training data.

Run in this directory with Python 3.10 or newer and its standard library.

```sh
python3 -B check.py
python3 -B bench.py
python3 -B bench.py --seed 980731 --rounds 7 --json > rerun.json
```

```python
from certificates import nonsingular, floor_total, floor_probe

a = [[1 + int(i == j) for j in range(5)] for i in range(5)]
assert nonsingular(a)
a[-1] = a[0][:]
assert not nonsingular(a)

assert floor_total([(5, 2), (5, -3), (-1, 1)]) == -1
terms = [(1, 3), (4, 6)]
assert floor_probe(terms) is None
assert floor_total(terms) == 1
```

Use lists or tuples of plain Python integers. Matrices must be nonempty and square. Each total is a sequence of numerator and nonzero denominator pairs. Either sign is allowed in either position. The empty total is zero. These functions assume the stated types and leave inputs unchanged.

## Is the matrix invertible over the rationals?

All methods check for a zero first row or column and handle triangular matrices by their diagonals. Below order five `nonsingular` goes straight to the full method. This cutoff is a cost heuristic. Otherwise `matrix_probe` does one elimination modulo the prime `p = 32749`. It saves the row order, multipliers and inverse pivots. A full set of pivots proves that the integer determinant is nonzero.

At the first missing pivot in column `k`, back substitution gives a right null vector modulo `p` with coordinate `k` equal to one and later coordinates zero. An exact integer zero residual proves singularity. If the missing pivot is early and the residual is nonzero, the probe stops without a decision.

**Why the last missing pivot is special.** Write `B = PA` in the final row order. Then `B ≡ LU mod p` with unit lower triangular `L` and a zero last row in `U`. The leading block of order `n−1` has determinant coprime to `p`, so it stays invertible modulo every power of `p`. Solving `Lᵀw = e_last` gives a left null vector modulo `p`. Both vectors have last coordinate one. A zero integer residual on either side proves singularity.

At modulus `m = pʲ` the invariants are `Bv ≡ 0` and `wᵀB ≡ 0` modulo `m`. If `B` is singular, clear denominators and divide out the gcd to obtain a primitive integer kernel vector `x`. Its last coordinate is a unit modulo `p`, since otherwise the leading block forces all coordinates to vanish modulo `p`. Uniqueness for the leading block gives `x = x_last v + m y` for some integer vector `y`. Therefore

```text
0 = wᵀBx = x_last wᵀBv + m wᵀBy .
```

The second term is divisible by `m²`. So is `wᵀBv`. A nonzero remainder proves nonsingularity.

**Reusing the elimination.** If the remainder vanishes, solve `Bu ≡ −Bv/m mod p` with last coordinate zero. The right side is orthogonal to `w` modulo `p` because `m²` divides `wᵀBv`. This suffices for consistency since the rank is `n−1`. The transpose gives the same argument with `v` and `w` exchanged. The saved triangular factors solve both leading systems. Replace `v` by the centered representative of `v + m u` modulo `mp` and update `w` similarly. The new residues vanish modulo `mp`, the last coordinates remain one, and the code recomputes integer residuals after centering.

Two lifts give tests through `p⁶` with one cubic field elimination and quadratic work per lift. These are arithmetic operation counts. The costs of exact products depend on operand sizes. A failed probe adds its entire cost to the fallback. Normalized rational kernels can require noninteger entries even for a singular matrix, as in `[[6, 3], [2, 1]]`.

The fallback `nonsingular_exact` uses pivoted Bareiss elimination. Before each pivot, active entries are minors bordering the selected prefix, whose determinant is `d`, initially one. With pivot `t` the bordered-minor identity gives the next entry as `(t aᵢⱼ − aᵢₖ aₖⱼ) / d`. Thus division is exact. Swapping unused rows preserves that prefix. A missing pivot proves dependence, and the final entry tests the determinant up to a sign.

## Round a sum of signed fractions down once

Suppose a shared bill has charges and credits prorated over different day counts. Rounding each line can change the result. `floor_total` rounds the net amount once toward negative infinity.

For `n > 0` terms with sum `S` and shift `s` let `L = Σ floor(2ˢ aᵢ / bᵢ)`. Python integer floor division handles negative ratios. Then `L ≤ 2ˢ S < L+n`. The integer `floor(2ˢ S)` is between `L` and `L+n−1` inclusive. If both endpoints shifted right by `s` agree, that integer after shifting is exactly `floor(S)`.

`floor_probe` first uses `12 + ceil(log₂ n)` bits. If needed, it replaces 12 by one more than the maximum denominator bit length, capped at 256, only when this increases precision. Either pass takes one division per term. Close boundaries and exact integer totals can defeat both. `floor_exact` combines pairs in a balanced tree using cross products, retaining equal denominators where possible, then divides once. All methods handle a common denominator directly. The tree can build large integers even when the final answer is small.

## How to read the experiment

[Recorded trials](measurements.json) and the [short report](SUMMARY.md) use generated inputs from [workloads.py](workloads.py). Each result is independently checked with rational arithmetic in [check.py](check.py), which also exercises all 19,683 ternary matrices of order three against an explicit determinant formula. The finite checks complement the arguments above.

* Dense matrices have order 18. Append column `Bz` to a strictly diagonally dominant block `B` and bottom row `[yᵀ, yᵀz + δ]`. Subtracting the weighted columns gives determinant `δ det B`. Transposition preserves it. The easy and linked cases use `δ = 1` and `0`. The two collision cases use `p` and `p⁵`. Medium and large dependencies replace one short coefficient by a signed 20–27 or 33–42 bit integer. Permuting medium rows and columns can change the normalized relation. Hidden and unresolved share a 64–80 bit coefficient and differ only by `δ = 0` versus `p⁶`. Mixed uses fresh data with eight easy, four linked and two each of medium, large, permuted and hidden. It contains no planted nonzero multiples of `p` as offsets.
* Totals combine 128 integer amounts with cyclic adjustments `rᵢ₋₁/dᵢ₋₁ − rᵢ/dᵢ`, each combined into one fraction. The adjustments cancel. After shuffling, one numerator changes by `δ`, giving known floor `M + δ // b` for integer total `M` and affected denominator `b`. Easy uses `±floor(b/3)`, boundary uses `±1` and integer uses zero. For each of five component widths from 16 to 112 bits, mixed contains six easy, three boundary and one integer request. Varied mixes widths within a request. Cap uses 48 terms with 160-bit components.
* Matrix controls test full rank modulo `p` alone or then `32719`, and witnesses with zero lifts at `p`, `65537` or `1073741789`, or one lift at `p` or `1073741789`. Total controls use one pass with 12, 64, 128 or 256 bits, or one more than the middle or maximum denominator width capped at 256, all plus `ceil(log₂ n)`. Every undecided control runs the same full fallback.

Each method is checked before timing. Each round shuffles method order and times a batch of independent calls with `process_time_ns`. The direct controls and small cases repeat the batch 64 times for clock resolution. Timing includes setup, arithmetic, decisions, fallback and output construction. Input generation, answer comparisons and route counts are outside the clock. Each median divides the median batch time by calls per round. The best fixed policy is selected by median for the whole row. Ratios above one favor the probe. `hits` counts certificates and `direct` counts shortcuts taken before probing.

The probe pays for itself when the full work avoided on proved requests exceeds all extra work for dispatch and proofs, including every miss. Hit counts alone can mislead when full costs vary. These targeted distributions establish no general speed guarantee.
