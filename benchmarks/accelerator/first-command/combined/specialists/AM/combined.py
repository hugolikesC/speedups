"""Exact totals for the scenic railway ticket desk and shuttle queue."""

from math import gcd, isqrt


def solve_curve(data):
    n, rule = data
    peak = rule[3] // 2
    margin = rule[4] + peak * peak
    # Strict overflow means squared distance is at most margin - 1.
    # The margin is 2..31 and the peak at least 5, so the left end fits.
    radius = isqrt(margin - 1)
    count = min(n - peak + radius, 2 * radius + 1)
    if count <= 0:
        return 0
    _, setup, variable = rule[5]
    # Active departures have offsets j - radius for j from 0 to count - 1.
    squares = count * radius * (radius - count + 1)
    squares += count * (count - 1) * (2 * count - 1) // 6
    return count * setup + variable[1] * (count * margin - squares)


def solve_rounded(data):
    n, a, b, seats, c = data
    # For R riders and remainder r, wait in half-gap units equals
    # (R*(R-seats) + r*(seats-r)) / seats. The gap is always even.
    half_gap = -c[5] // seats
    sx = n * (n - 1) // 2
    bulk = n * b * (b - seats) + a * (2 * b - seats) * sx
    bulk += a * a * sx * (2 * n - 1) // 3

    # Each period visits offset, offset+g, ... below seats once each.
    # Summing r*(seats-r) over this progression gives the correction below.
    g = gcd(a, seats)
    period = seats // g
    offset = b % g
    tail = n % period
    if tail * 2 > period:
        tail -= period
    mean6 = seats * seats - g * g + 6 * offset * (g - offset)
    correction = (n - tail) * mean6 // 6

    # Add a short prefix or remove the missing suffix. At most 28 seats
    # means at most 14 remainders, regardless of the number of trains.
    if tail:
        partial = 0
        for i in range(min(0, tail), max(0, tail)):
            r = (b + a * i) % seats
            partial += r * (seats - r)
        correction += partial if tail > 0 else -partial
    return half_gap * (bulk + correction) // seats
