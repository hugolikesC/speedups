"""Exact foam area for a wall with one extra panel per bay."""


def solve(bounds, expr):
    n = bounds[0][0]
    if n == 0:
        return 0

    _, faces, (_, across, up) = expr
    _, (_, width, (_, wider, _)), side_allowance = across
    _, (_, height, (_, taller, _)), end_allowance = up
    width += side_allowance
    height += end_allowance
    if n == 1:
        return faces * width * height

    # Factor n*(n+1)/24 out of the three sums over bays. The remaining
    # quadratic is evaluated in the last bay number, m = n-1.
    m = n - 1
    cross = wider * taller
    linear = 8 * wider * height + 4 * width * taller + cross
    quadratic = 12 * width * height + m * (linear + m * (3 * cross))
    return faces * n * (n + 1) * quadratic // 24
