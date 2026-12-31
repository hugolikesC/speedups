# Jumping over repeated sparse updates

A short request reads only the needed schedule prefix. A single field uses the geometric sum of the period’s affine map. For repeated periods the solver stores changed rows and their nonzero inputs. Several writes in a step read the same snapshot. After complete periods, the original partial period runs in order.

For a period map F(x) = Ax + b, every positive order of finite differences evolves by A. Equal displacement vectors therefore give an exact cycle of increments, possibly with net drift. The same argument holds over longer strides. A zero higher difference stays zero, so rising binomial coefficients extend the lower backward differences exactly.

The solver probes at most d + 1 periods in dimension d. If the checks fail, it replays a short remainder or composes the period by row substitution and applies binary powering. Dense products can erase sparsity. With period length p and t ticks, worst-case arithmetic takes O((p + log(t + 1)) d³) operations and O(p d²) storage. Wide integers increase operation costs.
