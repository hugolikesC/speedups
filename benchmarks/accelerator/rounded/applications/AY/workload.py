"""Calibrate a press printing pages with identical ink coverage.

Each page needs a fixed number of pump strokes. A slightly slow drive
carries fractional travel forward, but delivers ink only on a completed
stroke. After each page the shop scores the squared cumulative ink deficit
in square microlitres. A persistent shortfall costs more than a brief one.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    target = rng.randint(12, 48)
    dose = rng.randint(1, 6)  # microlitres per completed stroke
    d = rng.choice((48, 60, 72, 96, 120, 144))  # encoder ticks per stroke
    a = target * d - rng.randint(1, d // 6)
    phase = rng.randrange(d)

    # Page x ends after x+1 advances. The meter reads y complete strokes.
    b = a + phase
    # Expand the square of dose * (target * (x+1) - y).
    unit = dose * dose
    base = target * target * unit
    cross = -2 * target * unit
    c = (base, 2 * base, cross, base, cross, unit, 0, 0, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    # The drive falls short of its target by less than a stroke per page.
    target = (a + d - 1) // d
    phase = b - a
    lost = total = 0
    for _ in range(n):
        delivered, phase = divmod(phase + a, d)
        lost += target - delivered
        total += c[5] * lost * lost
    return total
