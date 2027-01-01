"""How many litres of garden water exceeded the daily allowance?

The first meter reading is the opening balance. Each later reading ends
one day. A decrease means the meter was reset to zero at the start of
that day, so the new reading is the entire day's consumption. Equal
readings mean no water was used. Unused allowance expires each day.
"""

from itertools import pairwise
from random import Random


def generate(seed, n):
    rng = Random(seed)
    allowance = rng.randrange(400, 1001, 50)
    reading = rng.randint(2000, 800000)
    readings = [reading] if n else []
    for _ in range(1, n):
        watering = rng.randrange(20)
        if watering < 3:
            used = 0
        elif watering == 3:
            used = allowance
        elif watering == 4:
            used = 2 * allowance + rng.randint(0, 100)
        else:
            used = rng.randint(allowance // 2, 3 * allowance // 2)

        # Only simulate resets that the readings can unambiguously show.
        if rng.randrange(365) == 0 and used < reading:
            reading = 0
        reading += used
        readings.append(reading)
    return readings, allowance


def total(readings, allowance):
    excess = 0
    for previous, current in pairwise(readings):
        used = current - previous if current >= previous else current
        if used > allowance:
            excess += used - allowance
    return excess


def check(readings, allowance):
    # Reconstruct a continuous meter and subtract the covered volume.
    if not readings:
        return 0
    offset = 0
    continuous = [readings[0]]
    covered = 0
    for i in range(1, len(readings)):
        if readings[i] < readings[i - 1]:
            offset += readings[i - 1]
        continuous.append(offset + readings[i])
        covered += min(allowance, continuous[i] - continuous[i - 1])
    return continuous[-1] - continuous[0] - covered
