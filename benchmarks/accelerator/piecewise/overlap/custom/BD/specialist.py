"""Cartage in cents for generated orchard plans with 8 to 200000 bays."""

from math import isqrt


def solve(n, expr):
    _, crates, fee = expr
    _, _, _, b, c, busy, usual = crates
    _, _, _, slope, offset, near, far = fee

    # Both integer roots count, and their difference is the square
    # root of the discriminant of the monic allocation polynomial.
    gap = isqrt(b * b - 4 * c)
    first = (-b - gap) // 2
    last = first + gap

    # The fee excludes both roots. The trailer margin exceeds the
    # largest qualifying distance, so the entire discount fits.
    trailer = -slope // 2
    radius = isqrt(trailer * trailer - offset) - 1
    left = max(first, trailer - radius)
    right = min(last, trailer + radius)
    shared = max(0, right - left + 1)

    extra = busy - usual
    total = n * usual + (gap + 1) * extra
    discounted = (2 * radius + 1) * usual + shared * extra
    return total * far - discounted * (far - near)
