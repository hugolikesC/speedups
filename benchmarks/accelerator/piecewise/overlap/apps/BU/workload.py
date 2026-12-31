"""Total seconds spent inspecting fasteners on a run of cabinet frames."""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(0 if seed is None else seed)

    # A trial lot of screws requires full inspection, including both ends.
    lot = rng.randint(n // 4, n // 2)
    first = rng.randint(1, n - lot - 1)
    last = first + lot - 1
    full = rng.choice((8, 10, 12))
    sample = rng.randint(1, 3)
    checks = ("if", "<=", 1, -first - last, first * last, full, sample)

    # A gauge fixture is serviced between two recorded frames.
    # Only intervening frames require a slower handheld check.
    downtime = rng.randint(1, n // 4 - 1)
    before = rng.randint(0, n - downtime - 2)
    after = before + downtime + 1
    handheld = rng.randint(9, 18)
    fixture = rng.randint(2, 5)
    seconds = ("if", "<", 1, -before - after, before * after, handheld, fixture)
    return n, ("*", checks, seconds)


def _frames(window):
    # The two frame numbers have sum -b and product c.
    _, _, _, b, c, inside, outside = window
    gap = isqrt(b * b - 4 * c)
    return (-b - gap) // 2, (-b + gap) // 2, inside, outside


def direct(n, expr):
    first, last, full, sample = _frames(expr[1])
    before, after, handheld, fixture = _frames(expr[2])
    total = 0
    for frame in range(n):
        checks = full if first <= frame <= last else sample
        seconds = handheld if before < frame < after else fixture
        total += checks * seconds
    return total
