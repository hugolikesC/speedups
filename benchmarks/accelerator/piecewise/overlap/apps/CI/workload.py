"""Grams of glaze for a commercial bakery's sequence of oven racks.

A wholesale order fills more trays per rack. A separate run of thickly
glazed buns uses more glaze per tray. Each tray holds twelve buns.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Both named racks belong to the wholesale order.
    first = rng.randint(1, n // 4)
    last = rng.randint(n // 2, 3 * n // 4 - 1)
    trays = ("if", "<=", 1, -first - last, first * last,
             rng.randint(14, 18), rng.randint(7, 11))

    # The glaze changes after one rack and returns to normal before another.
    before = rng.randint(n // 4, n // 2 - 1)
    after = rng.randint(3 * n // 4 + 1, n - 1)
    grams = ("if", ">", -1, before + after, -before * after,
             12 * rng.randint(10, 15), 12 * rng.randint(4, 8))
    return n, ("*", trays, grams)


def direct(n, expr):
    _, trays, grams = expr
    _, _, _, b, c, full, partial = trays
    _, _, _, e, f, thick, light = grams

    # Each discriminant is the squared distance between two rack numbers.
    width = isqrt(b * b - 4 * c)
    first = (-b - width) // 2
    last = first + width
    span = isqrt(e * e + 4 * f)
    before = (e - span) // 2
    after = before + span

    total = 0
    for rack in range(n):
        quantity = full if first <= rack <= last else partial
        per_tray = thick if before < rack < after else light
        total += quantity * per_tray
    return total
