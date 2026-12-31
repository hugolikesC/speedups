# Forward work for a sliding spring fixture

Four ordered marks define three gaps. Fixing one gap at length d leaves C(n − d, 3) placements after merging its endpoints. Weighting these counts by d gives A = C(n + 1, 5). Since d² = d + 2C(d, 2), the squared gap sums to A + 2C(n + 1, 6), or (n − 1)A/3.

Set m = n − 1. Total work in half-microjoules equals the product of five consecutive integers centered on m times (18 drag + m stiffness), divided by 360. Fewer than four marks give zero.

The solver assumes at most a trillion marks, drag from 30 through 750 and stiffness from 2 through 75. Above m = 750 it cancels 45 before multiplying, then shifts three bits. The numerator fits in 247 bits. Tests independently interpolate the degree-six total from seven small enumerations.
