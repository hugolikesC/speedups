"""Exact sum of squared ticker drift for the two generated displays."""

from math import gcd


def solve(n, a, b, d, c):
    # The gap depends only on the refresh difference z = y - x.
    # Initially 0 <= b < d and the clocks differ by 8 to 45 ppm.
    slope = a - d
    base, linear, square = c[0], c[2], c[3]
    if slope < 0:
        # Negate the floored difference exactly, including ties.
        slope, b, linear = -slope, d - 1 - b, -linear
    h = (slope * (n - 1) + b) // d
    if h <= 0:
        return n * base

    # Start at the final charge throughout. For each jump j -> j+1,
    # remove its price change from the prefix preceding that jump.
    rise = h * (linear + square * h)
    total = n * (base + rise)
    start = d - b + slope - 1
    if h <= slope:
        price = linear + square
        for _ in range(h):
            total -= price * (start // slope)
            start += d
            price += 2 * square
        return total

    # Prefix length is floor((start + d*j) / slope). The jump prices
    # sum to rise, and their first moment is sum(j * price[j]).
    moment = h * (h - 1) * (3 * linear + square * (4*h + 1)) // 6
    numerator = start * rise + d * moment

    # The remainders repeat in at most 45 jumps. Combine each residue's
    # arithmetic progression of prices, including an incomplete last lap.
    period = slope // gcd(d, slope)
    laps, tail = divmod(h, period)
    for first, stop, count in ((0, tail, laps + 1), (tail, period, laps)):
        weight = count * (linear + square * (2*first + 1 + (count - 1)*period))
        step = 2 * square * count
        for _ in range(first, stop):
            numerator -= weight * (start % slope)
            weight += step
            start += d
    return total - numerator // slope
