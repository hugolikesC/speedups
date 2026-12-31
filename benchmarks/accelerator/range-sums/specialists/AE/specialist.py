"""Exact byte total for every pair of adjacent timelapse segments."""


def solve(bounds, expr):
    n = bounds[0][0]
    if n < 3:
        return 0

    _, header, (_, stamps, grid) = expr
    _, timestamp, (_, left, right) = stamps
    f, g = left[1], right[1]
    stamp_bytes = timestamp * (f + g)
    grid_bytes = grid[1] * f * g

    # Count triples, triples with one marked interval on a given side,
    # and triples with one mark on each side. Factor their common product.
    factor = 20 * header + (n + 1) * (5 * stamp_bytes + (n + 2) * grid_bytes)
    return n * (n - 1) * (n - 2) * factor // 120
