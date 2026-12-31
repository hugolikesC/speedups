"""Exact sum of squared adjacent gaps over all three-line stock lists."""


def solve(bounds, expr):
    """Use the symmetry of the three positive line lengths and unused suffix."""
    m = bounds[0][0] - 1
    if m < 2:
        return 0
    gap = expr[1][1]
    lead = gap[1]
    pitch = gap[2][1]
    # C(n, 3) * lead^2 + 4 * C(n+1, 5) * pitch^2, with m = n-1.
    square = m * m
    return m * (square - 1) * (5 * lead * lead + (square - 4) * (pitch * pitch)) // 30
