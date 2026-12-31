"""Fence panel rental in cents for the generated yard schedules."""

from math import isqrt


def solve(n, expr):
    _, panels, rate = expr
    _, _, _, b, c, expanded, base = panels
    _, _, _, _, offset, reduced, daily = rate

    # The monic quadratic has integer roots, both included in the rental.
    gap = isqrt(b * b - 4 * c)
    opening = (-b - gap) // 2
    extra = expanded - base
    panel_days = base * n + extra * (gap + 1)

    # The ordered percentages guarantee opening <= change <= closing.
    # The change day itself already qualifies for the lower rate.
    change = -offset
    full_price_days = base * change + extra * (change - opening)
    return reduced * panel_days + (daily - reduced) * full_price_days
