"""Accumulate signed conveyor position relative to a commanded trajectory.

Every millisecond a reversible belt controller reads the lower edge of
the occupied encoder cell, even upstream of zero. It integrates measured
position minus target position in micrometre-milliseconds. Rounding can
lower each sample by almost a full cell, so the error accumulates.
"""

import random


def generate(seed, n):
    rng = random.Random(seed)
    pitch = rng.choice((5, 10, 20, 25))  # Micrometres per encoder cell
    origin = rng.choice((-1, 1)) * rng.randint(100, 3000)
    step = rng.choice((-1, 1)) * rng.randint(100, 1200)

    # Nanometres preserve the initial alignment and a steady speed error.
    # The nonzero error is less than a micrometre per tick, so the actual
    # travel cannot be an integral number of cells.
    drift = rng.choice((-1, 1)) * rng.randint(1, 30)
    a = 1000 * step + drift
    b = 1000 * origin + rng.randint(-50000, 50000)
    d = 1000 * pitch

    # A reading of y cells represents pitch*y micrometres.
    c = (-origin, -step, pitch, 0, 0, 0, 0, 0, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    target, step, pitch = -c[0], -c[1], c[2]
    position = b
    correction = 0
    for _ in range(n):
        measured = (position // d) * pitch
        correction += measured - target
        position += a
        target += step
    return correction
