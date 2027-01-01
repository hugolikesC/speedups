"""Score a camera focus motor sweeping backward past a calibrated focus mark.

Each control tick commands the greatest whole microstep at or below the
requested position. A quarter step below encoder zero gives a command of
minus one. Rounding down can reduce the squared error above the focus mark
and increase it below the mark. The score adds these errors over all ticks.
The synthetic sweep ignores travel stops.
"""

import random


def generate(seed, n):
    rng = random.Random(seed)
    d = rng.choice((12_000, 16_000, 20_000))  # control ticks per second
    a = -rng.randint(150, 245)  # signed microsteps per second
    reference = rng.randint(20, 160)  # in-focus microstep above encoder zero
    start = reference + rng.randint(500, 950)
    # Retain the fractional part of the requested starting position.
    b = start * d + rng.randrange(d)

    # Expanding the squared error gives y*y - 2*reference*y + reference**2.
    c = (reference * reference, 0, -2 * reference, 0, 0, 1, 0, 0, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    reference = -c[2] // 2
    score = 0
    for x in range(n):
        position = (a * x + b) // d
        error = position - reference
        score += error * error
    return score
