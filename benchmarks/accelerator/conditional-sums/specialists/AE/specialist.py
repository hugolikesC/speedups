"""Exact session fees in cents for the locker tariff."""


def solve(params):
    n = params["n"]
    paid = -params["free_c"]
    if n <= paid:
        return 0
    base = (n - paid) * params["rate"]
    if n < 3:
        return base

    from math import isqrt

    # Demand >= T iff (2*x - (n-1))**2 <= (n-1)**2 - 4*T.
    # The peak threshold is strict, so use the next integer score.
    span = n - 1
    square = span * span
    busy = (n - isqrt(square + 4 * params["busy_c"])) // 2
    peak = (n - isqrt(square + 4 * (params["peak_c"] - 1))) // 2

    # Each supplement covers [left, n-left) before the grace period.
    return (base + (n - busy - max(busy, paid)) * params["busy_add"]
            + (n - peak - max(peak, paid)) * params["peak_add"])
