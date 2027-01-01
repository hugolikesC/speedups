"""Score feed accuracy as a motor pulls extruded tubing past a cutter.

At each microstep the gauge reports the last millimetre mark passed.
A tip just upstream of the cutter reads minus one, so rounding down can
add nearly a millimetre of lag. Sum squared deviations from the intended
tip position in square micrometres to compare roller calibrations.
"""

import random


def generate(seed, n):
    rng = random.Random(seed)
    steps = rng.choice((3200, 6400))  # Microsteps per roller revolution
    nominal = rng.choice((96000, 128000, 160000))  # Micrometres per revolution
    advance = nominal // steps
    target = rng.choice((-1, 1)) * rng.randint(100, 500)

    # Calibration alters the travel per revolution. A small setup error
    # shifts the initial tip position relative to the signed target.
    a = nominal + rng.choice((-1, 1)) * rng.randrange(1, 200, 2)
    b = (target + rng.randint(-80, 80)) * steps
    d = 1000 * steps

    # Expand (1000*y - target - advance*x)^2 in square micrometres.
    c = (target * target, 2 * target * advance, -2000 * target,
         advance * advance, -2000 * advance, 1000000, 0, 0, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    target = -c[2] // 2000
    advance = -c[4] // 2000
    score = 0
    for tick in range(n):
        mark_mm = (b + tick * a) // d
        error_um = 1000 * mark_mm - (target + tick * advance)
        score += error_um * error_um
    return score
