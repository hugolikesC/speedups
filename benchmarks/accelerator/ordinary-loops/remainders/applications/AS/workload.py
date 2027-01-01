"""Charge used by a circular LED panel running a fill animation.

Each frame lights the clockwise arc from sector zero through the cursor,
including both ends. The last sector gives a full ring and sector zero
lights just one segment. The starting offset and movement per frame are
in sectors, with clockwise positive. The driver and each lit sector draw
fixed amounts of charge per frame, measured in microcoulombs.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    sectors = rng.choice((12, 16, 24, 30, 36, 48, 60, 72, 96))
    start = rng.randint(-12, 12)
    step = rng.choice((-5, -3, -2, -1, 1, 2, 3, 5))
    driver_uc = rng.randint(4, 18)
    sector_uc = rng.randint(2, 12)
    return n, sectors, start, step, driver_uc, sector_uc


def total(n, sectors, start, step, driver_uc, sector_uc):
    total = 0
    for i in range(n):
        position = (step * i + start) % sectors
        total += driver_uc + (position + 1) * sector_uc
    return total


def check(n, sectors, start, step, driver_uc, sector_uc):
    # Track the lit arc directly, wrapping its length into 1 through sectors.
    lit = start + 1
    sector_frames = 0
    for _ in range(n):
        while lit <= 0:
            lit += sectors
        while lit > sectors:
            lit -= sectors
        sector_frames += lit
        lit += step
    return n * driver_uc + sector_frames * sector_uc
