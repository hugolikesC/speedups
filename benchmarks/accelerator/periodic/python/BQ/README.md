# Jumping complete periods with separate offsets

Short runs apply simultaneous updates directly. A scalar period uses a geometric sum. For larger states, the solver checks up to d + 1 period boundaries, where d is the number of fields. It delays matrix construction so simple runs can finish after just a few observations.

Write one period as F(x) = Ax + b. Consecutive changes advance by A because subtraction cancels b. When a change recurs, the intervening block of changes repeats. Add its displacement for each whole copy. Every higher difference also advances by A. A zero difference stays zero, which makes extrapolation from the lower backward differences exact.

Otherwise, square the period and apply powers selected by the remaining period count. Applying (A, b) after (C, e) gives (AC, Ae + b). Sparse rows keep the offset separate throughout. Finally, apply the leftover schedule prefix in order.

For period length p and t ticks, the solver uses O((p + log(t + 1)) d³) arithmetic operations and O(d² + p) working space. Dense products and large integers increase costs.
