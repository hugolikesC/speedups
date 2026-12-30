"""Catalogue a fictional hourly wind log."""

import random


TITLE = "Wind observation catalogue by compass sector and speed"
DESCRIPTION = (
    "The catalogue groups hourly readings by the nearest of 16 compass points, "
    "clockwise from north. Each sector lists lighter winds first and keeps "
    "log order for equal speeds."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        # Bearings drift between occasional changes in the prevailing wind.
        if i == 0 or rng.randrange(36) == 0:
            bearing = rng.randrange(360)
            usual_speed = rng.randint(5, 40)
        else:
            bearing = (bearing + rng.randint(-15, 15)) % 360
        speed_kmh = usual_speed + rng.randint(-4, 4)
        day, hour = divmod(i, 24)
        reference = b"D%03d-H%02d" % (day + 1, hour)
        rows.append((reference, bearing, speed_kmh))
    return tuple(rows)


def primary(row):
    # In quarter degrees the sector width is 90 and the half width is 45.
    return ((4 * row[1] + 45) // 90) % 16


def secondary(row):
    return row[2]


def limit(n):
    return None
