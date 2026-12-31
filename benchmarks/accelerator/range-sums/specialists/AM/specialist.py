"""Closed sum of waiting postcard-seconds for increasing print runs."""


def solve(bounds, expr):
    n = bounds[0][0]
    if n < 2:
        return 0
    _, cards, seconds = expr
    first, step = cards[1], cards[2][1]
    # Extrapolated card counts immediately before and after the schedule.
    before = first - step
    after = first + n * step
    fixed = 4 * seconds[1] * (before + 2 * after)
    growth = (n - 2) * seconds[2][1] * (before + 3 * after)
    return n * (n - 1) * (fixed + growth) // 24
