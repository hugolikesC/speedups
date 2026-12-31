# Jumping through a schedule using changes in state

Write one complete period as F(x) = Ax + b. Two successive states differ
by v. Their images differ by Av because the offsets cancel. This also
holds for higher finite differences.

Short runs use direct simultaneous updates. A single field uses a geometric
sum. Otherwise the solver checks at most d + 1 periods in dimension d.
A repeated displacement
certifies a repeating sequence of changes. A zero higher difference stays
zero, so repeated summation with integer binomial coefficients gives the
remaining motion.

Otherwise, compose the linear parts in schedule order. Starting from the
last observed change, keep every field reachable through nonzero
coefficients. Other changes remain zero. Disconnected blocks advance
independently. Pairing consecutive changes replaces v by v + Av and A by
its square. Consume an odd first change before pairing. Finally execute
the leftover steps on the full state.

For period length p and q complete periods, dense work costs
O(d³(p + log(q + 1))) arithmetic operations and O(d²) auxiliary space.
Large integers and dense products can dominate.
