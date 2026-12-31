# Wood volume for interlocking storage box inserts

A workshop makes one sample of each insert size. It chooses a and b dividers in perpendicular directions, with 1 ≤ b ≤ a ≤ n to avoid counting rotations twice. Each layout comes in n heights spaced evenly from a starting height. Dimensions are in millimetres.

With clear cell width c and plywood thickness t, a panel spanning a dividers measures (a+1)c + at. Each crossing removes two half-depth slots. After subtracting those slots, the wood volume equals thickness times height times the effective length ab(2c+t) + (a+b)c.

The specialist sums heights separately. For each symmetric expression in a and b, adding the diagonal to the full square and halving yields the triangular sum. This gives a fixed number of integer operations.

The result measures finished dividers in cubic millimetres. It excludes box walls, floors and cutting waste. Huge sizes test arithmetic only.
