# Jumping through an affine schedule

Short runs apply the original rows simultaneously. For longer runs, probe up to six complete periods. If a period maps a vector to its linear transform plus an offset, the offset disappears when subtracting successive vectors. Equal increments therefore guarantee a repeating block of increments. Equal consecutive higher differences certify a polynomial continuation using integer binomial coefficients.

Otherwise compose the period in schedule order. Constant rows reset fields, sparse rows select and combine predecessors, and dense rows use dot products. Recheck density after squaring. When every row uses at most one predecessor, follow each path to its cycle and iterate the cycle’s scalar affine map directly.

Squaring can reveal polynomial growth hidden by alternating signs. A trace check suggests when to try forward differences. Only an exact zero difference certifies the jump. Binary powering handles remaining cases. Apply the unfinished period last.

For dimension d and period length m, worst case arithmetic costs O((m + log(ticks + 1)) d³). Workspace uses O(d²) integers. Dense mixtures can waste the initial probes.
