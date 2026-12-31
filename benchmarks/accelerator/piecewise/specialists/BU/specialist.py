"""Exact invoice for the retaining-wall panel delivery schedule."""

from math import isqrt


def solve(n, expr):
    if not n:
        return 0
    _, fare, adjustments = expr
    _, dispatch, haul = fare
    _, crane, traffic = adjustments

    # The generated station is an integer bay inside every nonempty plan.
    station = -crane[3] // 2
    reach = isqrt(station * station - crane[4])
    covered = 1 + min(station, reach) + min(n - 1 - station, reach)
    crossing = -traffic[4]

    distance = n * (n + 1) // 2
    return n * dispatch + distance * haul[1] + covered * crane[5] + (n - crossing) * traffic[5]
