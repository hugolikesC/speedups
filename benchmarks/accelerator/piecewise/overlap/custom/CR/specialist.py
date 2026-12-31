"""Snow clearance invoice in cents for two inclusive route stretches."""

from math import isqrt


def solve(n, expr):
    # Each generated monic quadratic has two integer markers inside the
    # route. Its root gap plus one counts all metres in the stretch.
    _, width, price = expr
    _, _, _, b, c, wide_passes, passes = width
    _, _, _, d, e, kerb_cents, cents = price
    wide = isqrt(b*b - 4*c) + 1
    kerb = isqrt(d*d - 4*e) + 1

    # Each metre is a unit cell. Twice the distance between stretch
    # centres is abs(b-d). Cap the overlap at the shorter length for
    # containment and at zero from below for disjoint stretches.
    shared = max(0, min(wide, kerb, (wide + kerb - abs(b - d)) // 2))

    extra = wide_passes - passes
    total_passes = n * passes + wide * extra
    kerb_passes = kerb * passes + shared * extra
    return cents * total_passes + (kerb_cents - cents) * kerb_passes
