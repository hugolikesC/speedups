"""Canvas rolls recorded by usable width in mm, remaining length in cm and tag."""

import random


TITLE = "Canvas rolls for the sail loft cutting rack"
DESCRIPTION = (
    "A sailmaker can stage six rolls on the rack to cut 300 mm strips lengthwise. "
    "Choose rolls with the least width left over, breaking ties by using shorter rolls first."
)
WIDTHS = (900, 914, 1000, 1200, 1220, 1370, 1500, 1524, 1800, 1830)


def make(n, seed):
    stock = random.Random(seed)
    return tuple(
        (stock.choice(WIDTHS), stock.randrange(150, 3001, 10), f"CV-{i + 1:04d}")
        for i in range(n)
    )


def primary(row):
    return row[0] % 300


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 6)
