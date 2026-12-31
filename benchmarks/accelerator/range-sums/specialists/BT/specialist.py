"""Exact playback duration for every contiguous window on a uniform grid."""


def solve(bounds, expr):
    n = bounds[0][0]
    spacing = expr[1][2]
    lead = expr[2]
    return n * (n + 1) * ((n + 2) * spacing + 3 * lead) // 6
