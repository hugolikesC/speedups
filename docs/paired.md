# Compare two rounded schedules

A packing station makes one box every two ticks. A second station follows the same schedule one tick later. The first station leads on the even ticks and the stations tie on the odd ticks. Over seven ticks the first leads four times.

```python
from speedups.paired import paired_sum

unit = (1,) + (0,)*9
left = (1, 0, 2)
right = (1, -1, 2)
assert paired_sum(7, left, ">", right, unit) == 4
assert paired_sum(10**15, left, ">", right, unit) == 5*10**14
```

At tick zero the second expression rounds down to −1. Here that represents one box behind the starting level. To model two nonnegative counts instead, add the same integer to both schedules by increasing each offset by its own divisor. This preserves the comparison. It changes any charge that depends on the first count.

## Choose a charge

Use `paired_sum(n, left, relation, right, yes, no)` or the same method on an [Accelerator](accelerator.md). For each integer `x` from zero through `n-1`, compute `y = (a*x+b)//d` from the left triple and `z` in the same way from the right triple. Add the first charge if `y` and `z` satisfy the relation, and the second otherwise. Omitting the second charge makes it zero.

Both charges are polynomials in **x and y**. The right quantity z is used only in the comparison. Each tuple gives the ten coefficients in the order below.

| Position | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Term | 1 | x | y | x² | xy | y² | x³ | x²y | xy² | y³ |

For example, charge one when the first station leads and the cube of its current count on ties. The leading ticks contribute four units. At ticks 1, 3 and 5 the counts are 0, 1 and 2, giving nine more units.

```python
from speedups.accelerator import Accelerator

cube = (0,)*9 + (1,)
engine = Accelerator(verify=True)
assert engine.paired_sum(7, left, ">", right, unit, cube) == 13
```

## Inputs and checks

- Use plain Python integers. The length is between zero and 10¹⁵ inclusive.
- Each line is a plain tuple of slope, offset and divisor. The slope and offset may have either sign and have magnitude at most 10¹⁵. The divisor is between 1 and 10¹⁵ inclusive.
- Use a plain string for the relation. Choose `<`, `<=`, `==`, `!=`, `>=` or `>`.
- Charges are plain ten-element tuples of integers with magnitude at most one million. Both are checked even on a zero-length input. Lists, booleans and subclasses of the expected types are rejected.
- The result is an exact Python integer. The input limits do not cap intermediate values or the result. The default and `reuse` strategies do all preparation within the call. The `direct` strategy uses an independent calculation with polynomial interpolation. Verification with the fast strategy runs both calculations and compares them.

## Why frequent changes can be cheap

The difference of two unrounded schedules is a straight line. Outside a one-unit interval of differences, an inclusive comparison has a fixed outcome. Inside the interval, the rounded values either tie or differ by one. A discrete antiderivative converts that choice into a difference of two fourth-degree totals. [The derivation](../benchmarks/accelerator/lattice-sums/PLAN.md) works even when the outcome alternates every tick.

See the [checked calls and fresh processes](../benchmarks/accelerator/lattice-sums/interface/RESULTS.md) for timing with validation included. Ordinary loops took less time for all 24 eight-position calls in memory in both passes. [Application-specific shortcuts](../benchmarks/accelerator/lattice-sums/RESULTS.md) were often faster on long inputs too. Use [tiered charges](tiered.md) for thresholds on a single rounded quantity and [rounded totals](rounded.md) for a fixed formula.
