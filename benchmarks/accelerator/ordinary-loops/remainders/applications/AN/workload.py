"""Alignment charges for a row of printed border tiles, in cents.

A transfer roll has registration marks every pitch mm. Each tile spans eight
repeats minus drift mm, so a positive drift means a slightly shorter tile.
At each nominal tile edge the jig moves forward to the first mark on or
after that edge. The printer charges a fixed fee per tile plus a rate per
mm of adjustment. The adjustment leaves the next nominal edge unchanged.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    pitch = rng.randint(10, 24)
    drift = rng.choice((-1, 1)) * rng.randint(1, 7)
    first_mark = rng.randrange(pitch)
    fee = rng.randint(3, 12)
    per_mm = rng.randint(1, 4)
    return n, pitch, drift, first_mark, fee, per_mm


def total(n, pitch, drift, first_mark, fee, per_mm):
    return sum(
        fee + per_mm * ((drift * i + first_mark) % pitch)
        for i in range(n)
    )


def check(n, pitch, drift, first_mark, fee, per_mm):
    # Follow the marks and tile edges in absolute millimetres along the roll.
    width = 8 * pitch - drift
    edge = 0
    mark = first_mark
    charge = 0
    for _ in range(n):
        while mark < edge:
            mark += pitch
        charge += fee + (mark - edge) * per_mm
        edge += width
    return charge
