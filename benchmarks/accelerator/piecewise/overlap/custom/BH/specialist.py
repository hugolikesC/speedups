"""Drill rental in cents for the generated workshop schedules."""

from math import isqrt


def solve(n, expr):
    # Both monic quadratics have integral roots inside the rental.
    # Each root is a billed minute, so add one to the root distance.
    _, quantity, price = expr
    _, _, _, qb, qc, peak, usual = quantity
    _, _, _, pb, pc, reduced, standard = price
    crew = isqrt(qb * qb - 4 * qc) + 1
    sale = isqrt(pb * pb - 4 * pc) + 1

    # Pickup precedes the sale, then return precedes expiry. Twice the
    # center separation is qb - pb. The shared minutes include both ends.
    shared = (crew + sale - (qb - pb)) // 2
    extra = peak - usual
    rented = usual * n + extra * crew
    discounted = usual * sale + extra * shared
    return rented * standard - discounted * (standard - reduced)
