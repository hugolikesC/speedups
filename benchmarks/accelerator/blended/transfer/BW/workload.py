"""Estimate seconds for a simulated greenhouse vent calibration series.

Each trial starts and ends at a 40 mm reference opening. The target settings
step down through that reference. A lamp study requires longer recordings
during a block of trials. Outside a band around the reference the technician
checks a second gauge. Some protocols also log a reference reading at zero
displacement. All durations and settings are synthetic research inputs.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    above = rng.randint(8, 16)
    below = above + rng.randint(4, 8)
    speed = rng.randint(1, 2)
    sweep = above + below
    period = max(speed + 1, (speed*n + sweep - 1) // sweep)
    # The position drops one millimetre per completed step. Even at full
    # length, (above + 1)*speed is strictly below the sweep width.
    a = -speed
    b = (above + 1) * period - 1

    first = n * rng.randint(16, 30) // 100
    last = n * rng.randint(58, 82) // 100
    ordinary = rng.randint(6, 12)
    lit = ordinary + rng.randint(4, 10)
    record = ("if", "x", "<=", 1, -first-last, first*last, lit, ordinary)

    distance = ("if", "y", "<", 0, 1, 0, ("-", 0, "y"), "y")
    travel = ("*", 2 * rng.randint(1, 3), distance)
    tolerance = rng.randint(2, 6)
    reference = 0
    if rng.randrange(2):
        reference = ("if", "y", "==", 0, 1, 0, rng.randint(3, 8), 0)
    gauge = ("if", "y", ">", 1, 0, -tolerance**2, rng.randint(10, 25), reference)
    return n, a, b, period, ("+", ("+", record, travel), gauge)


def direct(n, a, b, d, expr):
    """Add travel, recording and gauge time for each independent trial."""
    _, (_, record, travel), gauge = expr
    centre_sum = -record[4]
    width = isqrt(centre_sum**2 - 4 * record[5])
    first = (centre_sum - width) // 2
    last = first + width
    tolerance = isqrt(-gauge[5])
    reference_time = gauge[7][6] if gauge[7] else 0

    initial = 40 + b // d
    seconds = 0
    for x in range(n):
        opening = initial - ((-a) * x) // d
        distance = abs(opening - 40)
        seconds += travel[1] * distance
        seconds += record[6] if first <= x <= last else record[7]
        if distance > tolerance:
            seconds += gauge[6]
        elif opening == 40:
            seconds += reference_time
    return seconds
