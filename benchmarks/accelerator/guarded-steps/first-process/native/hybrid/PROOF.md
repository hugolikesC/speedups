# Why a successful jump is exact

`certify` accepts a prevalidated step rule and six states in chronological order, one period apart. On success `(endpoint, b)` advances the newest state by exactly `b * period` ticks. A `None` result leaves the caller at the newest state. The caller retains responsibility for validation, normal stepping and error reporting.

## From observations to a candidate

For each field, forward differences at the oldest observation give coefficients in the integer basis `C(t,k)`, where `C` denotes a binomial coefficient. A nonzero fifth difference rejects the candidate. Pascal’s identity shifts the other five coefficients forward five times so the current state is exactly `P(0)`. This follows the finite-difference idea in `guarded-steps/skip.py`.

The six values suggest a trajectory. The step rule must establish it. The checker carries the vector `P(t)` symbolically through one full period. Addition and subtraction act on coefficients. For multiplication the sum of input degrees bounds the degree of the product. If this bound is `d ≤ 4`, values at `0..=d` determine the product exactly. Larger products are declined.

## Long periods

A separate entry, `certify_line`, accepts three equally spaced observations. It requires equal successive displacements in every field, then takes the newest value and that displacement as the only two coefficients. From this point on the exact same interval proof and identity check apply. Predictions choose a candidate only.

## One interval shared by every check

Start with block indices `0 ≤ t < b` and shorten this interval whenever necessary. On nonnegative integer indices each `C(t,k)` is nonnegative and nondecreasing. A lower bound for a field is its constant coefficient plus all negative terms evaluated at `b - 1`. An upper bound uses all positive terms instead. These bounds widen monotonically with `b`, so binary search can find a shorter certified prefix. A guard that fails at zero ends the attempt.

This enclosure checks every evaluated signed 64-bit operation, including unused assignments and intermediate values that later cancel. Comparisons use a widened difference and prove that its sign or zero status preserves the selected outcome. Lazy conditions and conditional expressions follow only the arm proved reachable across the interval. Locals reset on every tick, and all returned fields read the same final environment.

For division construct integer polynomials satisfying `A = B*Q + R`. The constant terms use floor division. For a constant divisor, split each higher coefficient into a quotient and remainder. For a varying divisor, try a constant quotient and compute `R = A - B*Q`. Require `0 ≤ R < B` throughout for positive divisors or `B < R ≤ 0` for negative divisors. These conditions exclude zero and identify Python’s quotient and remainder uniquely. Only the requested result must fit a signed 64-bit integer, so `MIN % -1` is allowed.

## Closing the induction

Every resulting field must equal its candidate shifted by one, coefficient for coefficient. The proof then gives `step^period(P(t)) = P(t+1)` for every integer index in the common interval. Starting at `P(0)`, induction gives the endpoint `P(b)`. The checker evaluates the proven output at `b - 1` to obtain it.

Checked 128-bit proof arithmetic, conservative bounds, degree limits, 96 active names and a budget of 262,144 expression and condition visits can shorten or decline a jump. Each refusal is safe. The caller can continue with ordinary execution.

## Independent checks

The tests generate observations and verify claimed endpoints with separate concrete transitions. Run from this directory with the [reader](../reader.rs) in its parent.

```sh
nice -n 18 rustc --edition=2021 -Funsafe-code --test proof_test.rs -o proof_test
nice -n 18 ./proof_test --test-threads=1
```
