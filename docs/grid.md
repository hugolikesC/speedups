# Sum a clipped grid

A shop can include up to seven items in a kit. Choose x small items and y large items. How many different count pairs fit, including the empty kit?

```python
from speedups.grid import grid_sum

unit = (1,) + (0,)*9
limit = ((1, 1, 7),)
assert grid_sum(8, 8, limit, unit) == 36
```

The two dimensions allow counts from zero to seven. The rule requires `x+y <= 7`. When x is zero, y has eight choices. When x is seven, y has one choice. Adding eight through one gives 36.

To count the possible pairs of one small and one large item in all kits, give each kit weight xy. The empty kit contributes zero.

```python
from speedups.accelerator import Accelerator

pairs = (0, 0, 0, 0, 1, 0, 0, 0, 0, 0)
engine = Accelerator(verify=True)
assert engine.grid_sum(8, 8, limit, pairs) == 126
```

## The contract

Call `grid_sum(width, height, rules, coefficients)` or the same method on an [Accelerator](accelerator.md). The return value is a single exact integer. Each position has integer coordinates `0 <= x < width` and `0 <= y < height`. A rule `(u,v,w)` keeps positions satisfying `u*x + v*y <= w`. Every rule must hold. Pass an empty tuple for the entire rectangle.

| Input | Allowed values |
| --- | --- |
| Width and height | Plain integers from zero to 10¹⁵ inclusive |
| Rules | A plain tuple containing zero to 48 plain triples of integers |
| u and v | Signed integers of magnitude at most 10¹⁵ |
| w | Signed integer of magnitude at most 10³⁰ |
| Coefficients | A plain tuple of ten integers of magnitude at most one million each |

The coefficient order is **1, x, y, x², xy, y², x³, x²y, xy², y³**. Negative weights are allowed. Lists, booleans and subclasses of the required types are rejected. Empty dimensions, an impossible condition or no retained points give zero, after input checks.

For strict inequality decrease the right side by one. For a lower bound negate both sides. For equality include both directions. These transformations must stay inside the input limits.

```python
same = ((1, -1, 0), (-1, 1, 0))
assert grid_sum(10**15, 10**15, same, unit) == 10**15
```

## What stays small

Away from the ends of the grid the highest permitted row comes from one of a few straight lines. So does the lowest. The implementation finds where each boundary matters, then totals whole spans with [rounded sums of powers](../benchmarks/accelerator/lattice-sums/quartic/RESULTS.md). An interval can be thinner than one row. Empty columns cancel exactly. No floating-point approximation, answer cache or work carried over from a previous input is needed.

The default and `reuse` strategies use the selected method. The `direct` strategy checks every relevant pair of boundaries and uses interpolation. The optional `verify=True` setting with the fast strategy compares the two answers. Verification can be considerably more expensive.

[The arithmetic study](../benchmarks/accelerator/grid-totals/RESULTS.md) compares 24 methods and application-specific shortcuts. The [first-call study](../benchmarks/accelerator/grid-totals/interface/RESULTS.md) separates checking the inputs from starting an entire program. The smallest grids favored loops. A specialized formula can be faster even on the largest inputs. Use [paired charges](paired.md) if the second quantity is a rounded schedule used only in a comparison.
