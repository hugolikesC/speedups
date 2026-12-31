"""Sum squared spacing errors for the quadratic calibration strip."""


def solve(bounds, expr):
    n = bounds[0][0]
    if n < 2:
        return 0

    # The squared miss contains (later - earlier) times the rate.
    rate = expr[1][2]
    curvature = rate[2][1]
    tilt = rate[1] + curvature * (n - 1)
    square = n * n
    return square * (square - 1) * (
        15 * tilt * tilt + curvature * curvature * (square - 4)
    ) // 180
