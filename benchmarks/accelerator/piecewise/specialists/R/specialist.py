"""Closed sum for the growing print run and its two meter thresholds."""

from math import isqrt


def solve(n, expr):
    if not n:
        return 0
    _, deposit, invoice = expr
    _, _, rate = deposit
    _, _, _, b, covered_offset, warranty, later = rate
    _, _, _, _, heavy_offset, heavy, standard = later

    # Twice the opening meter is x*(x+b). The first nonnegative day for
    # x*(x+b)+c is the first with 2*x+b > floor(sqrt(b*b-4*c-1)).
    base = b * b - 1
    first = (isqrt(base - 4 * covered_offset) - b) // 2 + 1
    second = (isqrt(base - 4 * heavy_offset) - b) // 2 + 1

    # Price everything at the heavy rate, then adjust two nested prefixes.
    twice = heavy * n * (n + b)
    twice += (standard - heavy) * second * (second + b)
    twice += (warranty - standard) * first * (first + b)
    return twice // 2 + invoice[5]
