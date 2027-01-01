"""Sum the reduced commission, then add the full-rate premium where due.

The invoice is a*i**2 + b*i + c with positive a. Completing the square
turns the budget test into (2*a*i - shift)**2 <= discriminant. Its left
side is an integer square, so the integer square root gives exact inclusive
bounds even when a quote equals the budget or differs by just one cent.
"""

from math import isqrt


def _invoices(stop, a, b, c):
    # Sum 1, i and i squared over the half-open prefix with denominator 6.
    return stop * (6 * c + (stop - 1) * (3 * b + a * (2 * stop - 1))) // 6


def total(n, copies, bundle, pages, per_page, setup, budget, increase, full, reduced):
    if n == 0:
        return 0
    a = 4 * bundle * per_page
    b = (4 * copies + bundle * pages) * per_page
    c = setup + copies * pages * per_page
    commission = reduced * _invoices(n, a, b, c)

    shift = increase - b
    discriminant = shift * shift - 4 * a * (c - budget)
    if discriminant < 0:
        return commission

    radius = isqrt(discriminant)
    scale = 2 * a
    start = max(0, (shift - radius + scale - 1) // scale)
    stop = min(n, (shift + radius) // scale + 1)
    if start < stop:
        eligible = _invoices(stop, a, b, c) - _invoices(start, a, b, c)
        commission += (full - reduced) * eligible
    return commission
