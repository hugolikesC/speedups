"""Exact service accrual for the compressor lease expression."""

from math import isqrt


def solve(n, expr):
    if n == 0:
        return 0
    _, (_, hourly, (_, _, rate)), (_, rebate, visit) = expr
    # The guard's constant is 2 minus the full lease's wear points.
    points = 2 - rate[4]
    # Hour h stays ordinary precisely when (2h+1)^2 <= 4*points - 3.
    ordinary_hours = (isqrt(4 * points - 3) - 1) // 2
    ordinary_points = ordinary_hours * (ordinary_hours + 1) // 2
    late = rate[5]
    total = n * hourly + late * points + (rate[6] - late) * ordinary_points

    credit_hours = -rebate[4]
    total += (n if n < credit_hours else credit_hours) * rebate[5]
    if -visit[4] < n:
        total += visit[5]
    return total
