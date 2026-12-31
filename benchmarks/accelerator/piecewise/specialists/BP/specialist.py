"""Exact depot charges from one cumulative capacity threshold."""

from math import isqrt


def _waiting(k, orders, first, g):
    """Total parcel waits after the first k waves that leave a backlog."""
    return k * orders - k * (k + 1) * (3 * first + 2 * g * (k - 1)) // 6


def solve(n, expr):
    _, booked, penalties = expr
    orders = booked[4]
    if not n or not orders:
        return 0

    # Capacity through k waves is g*k*k + slope*k. Strictly below the
    # order count means at most orders-1, even at an exact capacity tie.
    g, slope = -booked[2], -booked[3]
    first = slope + g
    k = (isqrt(slope * slope + 4 * g * (orders - 1)) - slope) // (2 * g)
    if k >= n:
        waves = k = n
    else:
        waves = k + 1

    _, dispatch, reservation = booked[5]
    spaces = waves * (slope + g * waves)
    total = waves * dispatch + reservation[1] * spaces
    if not k:
        return total

    rate = penalties[2]
    deadline, late, regular = -rate[4], rate[5], rate[6]
    waits = _waiting(k, orders, first, g)
    if k <= deadline:
        return total + regular * waits
    early = _waiting(deadline, orders, first, g)
    return total + regular * early + late * (waits - early)
