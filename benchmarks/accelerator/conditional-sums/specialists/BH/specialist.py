"""Exact catalogue prices for the increasing backdrop dimensions."""

from math import isqrt


def _area(count, minimum, first, base, slope, stride):
    """Bill the minimum throughout, then add excess for the last k sizes."""
    total = count * minimum
    k = count - first
    if k > 0:
        # At index first+j the excess is base + slope*j + stride*j*j.
        total += k * base + k * (k - 1) * (3 * slope + stride * (2 * k - 1)) // 6
    return total


def solve(params):
    n = params["n"]
    minimum = params["minimum_area"]
    custom = params["custom_price"]
    # Size zero is below the area, stock and tape thresholds.
    if n <= 1:
        return n * minimum * custom

    a, b, c = params["area_a"], params["area_b"], params["area_c"]
    # Below the minimum exactly when (2*a*x+b)^2 < b*b-4*a*c.
    first = (isqrt(b * b - 4 * a * c - 1) - b) // (2 * a) + 1
    base = (a * first + b) * first + c
    slope = 2 * a * first + b
    area = _area(n, minimum, first, base, slope, a)
    price = area * custom

    # Inclusive stock band. Negating a floor gives the lower ceiling.
    u, v, w = params["band_a"], params["band_b"], params["band_c"]
    radius = isqrt(v * v - 4 * u * w)
    lo = -((v + radius) // (2 * u))
    if lo < n:
        end = (radius - v) // (2 * u) + 1
        until = area if end >= n else _area(end, minimum, first, base, slope, a)
        stock = until - _area(lo, minimum, first, base, slope, a)
        price -= stock * (custom - params["stock_price"])

    # Both vertical edges are taped only above the width limit.
    start = (-params["wide_c"]) // params["wide_b"] + 1
    if start < n:
        price += params["tape_price"] * (n - start) * (2 * params["height"] + start + n - 1)
    return price
