"""Exact charge for the increasing return trips on one mileage account."""

from math import isqrt


def solve(n, expr):
    if n == 0:
        return 0
    _, dispatch, usage = expr
    p = usage[3]
    target = -usage[4]
    reduced = usage[5][1]
    _, charge, credit = usage[6]
    regular = charge[1]

    # Mileage after k trips is k*(k+p). The last prefix strictly below
    # target covers at most target-1. Its next trip still pays full price.
    k = 1 + (isqrt(p * p + 4 * (target - 1)) - p) // 2
    base = n * (dispatch + reduced * (n + p))
    return base + (regular - reduced) * k * (k + p) - credit[5]
