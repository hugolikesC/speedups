"""Exact packed storage for the nested square crop comparison sheets."""


def solve(bounds, expr):
    """Sum all canvases using only the radius count, pixel size and gutter."""
    n = bounds[0][0]
    if n < 2:
        return 0
    pixel_bytes = expr[1]
    gutter = expr[2][2][2]
    # For outer radius i the i inner widths sum to i squared. This leaves
    # i(2i+1)(3i+1+gutter) pixels at that radius, a cubic in i.
    twice_pairs = n * (n - 1)
    return pixel_bytes * twice_pairs * (9 * twice_pairs + (10 + 4 * gutter) * n + gutter - 2) // 6
