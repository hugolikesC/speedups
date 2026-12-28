# Fold reflected samples before Euclidean floor summation

A rounded schedule can contain a long stretch whose total is known from its endpoints. Pair the first sample with the last, the second with the penultimate, and so on. For example, a crop that removes 3,880 rows from each end of a 13,860-row trapezoid keeps 6,100 rows. If the width narrows from 20,000 pixels by 5,741 pixels on each side, the clipped total is exactly `6100 * (20000 - 5741) = 86979900`. Both edges disappear from the floor summation.

`improved(payload)` accepts the four original integer schedule formats. Each call processes records in order and returns the full tuple of answers. It needs actual schedule parameters and only aggregate outputs. Another use is estimating rounded timestamp totals for a batch of evenly spaced audio events after conversion to a different sample rate.

## The pairing rule

Opposite numerators of an affine progression have constant sum. If this sum is `q*m - 1`, their floors after division by positive m sum to `q - 1`. Write one numerator as `p*m + r` with `0 <= r < m`. The partner has remainder `m - 1 - r`. Summing the identity over all positions and halving also handles a middle position paired with itself.

* **Storage** rounds upward. When the first and last sizes sum to `q*m + 1`, subtract one from each and apply the rule. Each pair uses `q + 1` blocks. The logical total is the record count times the sum of endpoint sizes divided by two.
* **Dimmer** uses the target minus the current level as slope a. Over n displayed samples the term at index zero adds no displacement. Indices 1 through n−1 pair to n. When `n*a` has remainder `duration - 1`, their displacement sum is `(n-1) * floor(n*a/duration) / 2`. The same quotient advances the level.
* **Shutter** measures phases relative to the opening. If the endpoint phases add to −1 modulo an even period and the pulse occupies exactly half the period, the two remainders lie in opposite halves. Exactly half the samples hit. This condition cannot hold for an odd sample count.

## A larger fold for clipped faces

For height h and horizontal displacement a, the edge correction at row i from the top is

```
E(i,a) = ((2*i+1)*a + h-1) // (2*h)
```

The mirrored correction is `E(h-1-i,a) = a + E(i,-a)`. The sum `E(i,a) + E(i,-a)` is zero except at an exact half pixel, where both corrections round down and the sum is −1. Thus a centered strip of c rows contributes `(c*a - ties)/2` on that edge. For `g = gcd(h,a)`, a tie requires both `h/g` and `a/g` odd. In that case `2*i+1` must be an odd multiple of `h/g`. Two integer quotients count those rows.

If the crop removes L rows above and R below, its overlap with its mirror is centered. Only `min(n, abs(L-R))` rows remain on one side. Opposing edge displacements share a single sum even on that remainder, with the same tie correction. Identical displacements cancel outright.

## Residual work and limits

The general fallback combines the original nearest-period reduction and Euclidean floor summation with the rival's integer half-pixel intercept and joint pulse counting. For pulses, reflecting a residue r to `width - 1 - r` modulo m preserves membership. This permits the shorter step in either direction. Each complete pulse gets a fixed number of visits plus a possible extra. Reading the crossings backwards starts that smaller count at the final phase modulo the step. The first and last partial pulses receive explicit corrections.

Short fades use direct terms or remove a short hidden suffix from a complete ramp. For longer fades, cutting at the nearest complete period leaves positive indices strictly below the period, hence no integer ties. For residual slope r between zero and m, the sum over indices 1 through n is `n*h - sum(floor(j*m/r), j=1..h)` with `h = floor(n*r/m)`. This counts crossed levels. The new indices remain below the new period. Complementing a large slope uses the tie-free pair sum `i - 1` and keeps the new denominator at most half as large. No intercept division is needed in this descent.

An exact endpoint fold takes constant arithmetic work on fixed-width integers. The four constructed folds in `check.py` require no Euclidean descent or period search. Literal replay covers 31,485 floor terms. Both earlier algorithms already use logarithmic reductions on irregular long records. In the worst case the new method still takes logarithmically many rounds per residual sum, plus any greatest common divisor work. Large integers cost more per operation. Temporary arithmetic uses a bounded number of integers beyond the records and output.

On the two example raster inputs the fold reduced represented edge terms from 71,230 to 24,670 and from 67,434 to 28,418 **before** period and Euclidean reduction. These are lengths of mathematical sums. They cannot predict elapsed time. A mostly one-sided crop can pay for tie checks while shortening the descent very little. Generic storage sizes rarely meet the endpoint condition, so the extra division can lose. Short fades may also favor the rival's simpler dispatch.

Run `python3 -B check.py trial.py competitor.py` with the two trusted sources. The checks compare all five full typed replies on both example seeds, the folds, boundary cases and irregular schedules with small continued fraction quotients.
