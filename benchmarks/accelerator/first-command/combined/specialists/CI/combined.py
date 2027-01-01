"""Backdrop costs and humidity probe wiring for the stepped gallery."""

from math import gcd, isqrt


def _area(k, a, b, base):
    # Sum base + b*x + a*x^2 for the first k prints.
    return k * base + k * (k - 1) * (3*b + a*(2*k - 1)) // 6


def solve_curve(data):
    n, (_, (_, width, height), rate) = data
    _, _, a, b, c, standard, oversize = rate
    base = width[1] * height[1]
    # The rate test is area minus the limit. Area starts below the
    # limit and strictly increases. An exact root still pays standard.
    normal = (isqrt(b*b - 4*a*c) - b) // (2*a) + 1
    area = _area(n, a, b, base)
    if n <= normal:
        return standard * area
    return oversize * area - (oversize - standard) * _area(normal, a, b, base)


def solve_rounded(data):
    n, a, b, d, costs = data
    lead, increase, run, _, pitch = costs[:5]
    # Provision every row for the last row's hub count, then remove
    # each additional hub's cable cost from the rows before it appears.
    last = (a*(n - 1) + b) // d
    total = n * (lead + last*run) + n*(n - 1)//2 * (increase + last*pitch)
    initial, phase = divmod(b, d)
    added = last - initial
    if added <= 0:
        return total

    # New hub j first appears at ceil((d*(j+1)-phase)/a). These rows
    # form at most three progressions for 2 to 4 probes and 8, 12 or 16 ports.
    g = gcd(a, d)
    period, stride = a // g, d // g
    for j in range(min(period, added)):
        first = (d*(j + 1) - phase + a - 1) // a
        k = (added - j + period - 1) // period
        # The excluded prefix of length L costs run*L + pitch*L*(L-1)/2.
        # Sum L and L^2 over the k terms starting at first with step stride.
        rise = (k - 1) * stride
        lengths = k * (2*first + rise) // 2
        squares = k*first*(first + rise) + k*rise*stride*(2*k - 1)//6
        total -= run*lengths + pitch*(squares - lengths)//2
    return total
