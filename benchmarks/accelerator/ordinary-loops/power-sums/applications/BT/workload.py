"""Measure the spread of survey points on a precision calibration stage.

The stage reports signed planar coordinates in nanometres. A probe surveys
a rectangular patch starting 400 to 950 mm east or west of the datum.
The fixed instrument centre is measured separately. Summing the squared
distances from that centre gives the numerator of the mean squared radius
in square nanometres. An empty patch contributes zero.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Round the square root to the nearest integer, then fit whole rows.
    width = isqrt(n)
    if n > width * (width + 1):
        width += 1
    height = (n + width // 2) // width if width else 0

    pitch = rng.choice((20, 50, 100))
    west = rng.choice((-1, 1)) * rng.randint(400_000_000, 950_000_000)
    south = -(height // 2) * pitch
    east = west + width * pitch
    north = south + height * pitch
    centre_x = rng.randint(-5_000_000, 5_000_000)
    centre_y = rng.randint(-5_000_000, 5_000_000)
    return west, east, south, north, pitch, centre_x, centre_y


def total(west, east, south, north, pitch, centre_x, centre_y):
    squared_radius = 0
    for x in range(west, east, pitch):
        for y in range(south, north, pitch):
            squared_radius += (x - centre_x) ** 2 + (y - centre_y) ** 2
    return squared_radius


def check(west, east, south, north, pitch, centre_x, centre_y):
    # Along one axis, the mean square is the squared mean plus the
    # variance of equally spaced positions, pitch**2 * (count**2 - 1) / 12.
    def axis_sum(count, first):
        twice_mean = 2 * first + (count - 1) * pitch
        return count * (3 * twice_mean**2 + (count**2 - 1) * pitch**2) // 12

    width = len(range(west, east, pitch))
    height = len(range(south, north, pitch))
    # Each x occurs once per row and each y once per column.
    return height * axis_sum(width, west - centre_x) + width * axis_sum(
        height, south - centre_y
    )
