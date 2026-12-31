"""Estimate concert lighting energy in joules, one second per sample.

A second bank of lights joins the stage wash. A brighter cue begins while
both banks are on and continues after the second bank switches off.
Inactive fixtures draw no power in this model.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    join, brighten, leave, dim = sorted(rng.sample(range(1, n), 4))
    base = 4 * rng.randint(1, 5)
    full = base + 4 * rng.randint(1, 4)
    low = 5 * rng.randint(4, 12)
    high = low + 5 * rng.randint(8, 25)

    # Both roots are lit seconds for the extra bank.
    count = ("if", "<=", 1, 1 - join - leave, join * (leave - 1), full, base)
    # The bright cue lies strictly between its two roots.
    watts = ("if", ">", -1, brighten + dim - 1, -(brighten - 1) * dim, high, low)
    return n, ("*", count, watts)


def direct(n, expr):
    _, fixtures, power = expr
    _, _, _, b, c, full, base = fixtures
    _, _, _, e, f, high, low = power

    # Recover the four switch times once, then follow the cue sheet.
    gap = isqrt(b * b - 4 * c)
    join, leave = (-b - gap) // 2, (-b + gap) // 2 + 1
    gap = isqrt(e * e + 4 * f)
    brighten, dim = (e - gap) // 2 + 1, (e + gap) // 2
    joules = 0
    for second in range(n):
        lights = full if join <= second < leave else base
        watts = high if brighten <= second < dim else low
        joules += lights * watts
    return joules
