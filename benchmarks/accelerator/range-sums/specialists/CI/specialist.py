"""Exact onboard seconds across all forward journeys of a local service."""


def solve(bounds, expr):
    n = bounds[0][0]
    if n < 2:
        return expr[1][2][1] if n else 0

    mean_run = expr[1][2]
    dwell = expr[2][1]
    # Mirror journeys have the same length and complementary endpoints.
    run = mean_run[1] + (n - 1) * mean_run[2][1]
    return n * (n + 1) * ((n + 2) * run + (n - 1) * dwell) // 6
