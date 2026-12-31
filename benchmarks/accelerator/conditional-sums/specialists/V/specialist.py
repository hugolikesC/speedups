"""Exact replacement allowance for the workshop's three fixed policies."""

from math import isqrt


def solve(params):
    n = params["n"]
    if not n:
        return 0

    # Twice the cumulative volume before month t is t*(a*t+b).
    a = params["wear_a"]
    b = params["wear_b"]
    volume2 = n * (a*n + b)

    # Light months satisfy (2*a*x+b)^2 < discriminant. The left
    # factor is positive, and subtracting one excludes an exact tie.
    disc = b*b - 4*a*params["wear_c"]
    first_heavy = (isqrt(disc - 1) - b) // (2*a) + 1
    light = params["light"]
    wear2 = light * volume2
    if first_heavy < n:
        prior2 = first_heavy * (a*first_heavy + b)
        wear2 += (params["heavy"] - light) * (volume2 - prior2)

    backed = params["backed"]
    total = wear2 // 2 + n * backed
    expired = n + params["age_c"]
    if expired > 0:
        total += expired * (params["full"] - backed)

    # The two supplier dates are integer roots. Their distance is
    # the square root of the monic discriminant. Both dates qualify.
    dates = -params["aid_b"]
    width = isqrt(dates*dates - 4*params["aid_c"])
    first = (dates - width) // 2
    if n > first:
        total -= min(n - first, width + 1) * params["credit"]
    return total
