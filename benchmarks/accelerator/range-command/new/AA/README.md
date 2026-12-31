# Travel to inspect printer sheet gutters

A printer proofs two runs of equal-width cards side by side. The first design occupies one through n columns. The second occupies at least one column and at most as many as the first. Each layout gets one sheet. An inspection head returns to the left datum after checking each internal gutter.

The loop indices count extra columns beyond the first of each design. Their sum plus one gives the gutter count g. If the first centre is f millimetres from the datum and successive centres are p millimetres apart, round trips total `2fg + pg(g−1)` per sheet.

This expression is symmetric in the two indices. Half the full square sum plus half the diagonal counts each requested layout once. Summing the linear and quadratic terms gives the fixed formula in the specialist.

The model ignores sheet width limits, loading and settling time.
