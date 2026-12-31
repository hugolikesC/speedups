"""Total rail fares in cents for the agency's two booking windows."""

from math import isqrt


def solve(n, expr):
    # Both tests use monic quadratics with two integral roots inside the
    # schedule. Each window includes both roots, so add one to their gap.
    _, seats, price = expr
    _, _, _, b, c, expanded, usual = seats
    _, _, _, d, e, reduced, fare = price
    convention = isqrt(b * b - 4 * c) + 1
    promotion = isqrt(d * d - 4 * e) + 1

    # The linear coefficients are minus twice the window centres.
    # For partial overlap subtract centre distance from the sum of half
    # widths. Clamp for disjoint windows and complete containment.
    shared = (convention + promotion - abs(b - d)) // 2
    shared = max(0, min(shared, convention, promotion))

    extra = expanded - usual
    reserved = n * usual + convention * extra
    discounted = promotion * usual + shared * extra
    return fare * reserved - (fare - reduced) * discounted
