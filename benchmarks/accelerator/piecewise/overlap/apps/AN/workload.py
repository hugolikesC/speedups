"""Bakery staffing invoice in cents over consecutive fifteen-minute slots.

The staffing agency charges a morning premium. Extra packers join for
wholesale dispatch before the premium ends and stay through cleanup.
"""

import random


def generate(seed, n):
    rng = random.Random(seed)
    # Both windows include their first and last slots.
    early = rng.randint(1, n // 8)
    join = rng.randint(2 * n // 8, 3 * n // 8)
    cutoff = rng.randint(n // 2, 5 * n // 8 - 1)
    leave = rng.randint(5 * n // 8, 6 * n // 8)

    core = rng.randint(2, 5)
    full = core + rng.randint(1, 4)
    regular = rng.randrange(400, 676, 25)
    premium = regular + rng.randrange(50, 151, 25)

    # Opposite leading signs describe the same inclusive endpoint rule.
    crew = ("if", "<=", 1, -join - leave, join * leave, full, core)
    price = ("if", ">=", -1, early + cutoff, -early * cutoff, premium, regular)
    return n, ("*", crew, price)


def direct(n, expr):
    _, crew, price = expr
    _, _, a, b, c, full, core = crew
    _, _, d, e, f, premium, regular = price
    cents = 0
    for slot in range(n):
        workers = full if a * slot * slot + b * slot + c <= 0 else core
        rate = premium if d * slot * slot + e * slot + f >= 0 else regular
        cents += workers * rate
    return cents
