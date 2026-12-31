"""Exact warehouse rental in cents for the generated pallet schedule."""

from math import isqrt


def solve(n, expr):
    # Each monic quadratic includes both integer roots. The events obey
    # 0 < arrival < discount < dispatch < expiry < n.
    _, _, _, b, c, loaded, regular = expr[1]
    _, _, _, d, e, reduced, standard = expr[2]
    occupied = isqrt(b * b - 4 * c) + 1
    discounted = isqrt(d * d - 4 * e) + 1

    # Twice the center distance is b - d. Subtract it from the sum
    # of the two widths to obtain twice the shared hours.
    shared = (occupied + discounted - (b - d)) // 2

    extra = loaded - regular
    space_hours = regular * n + extra * occupied
    discount_hours = regular * discounted + extra * shared
    return standard * space_hours - (standard - reduced) * discount_hours
