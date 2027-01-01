"""Score focus alignment across a tilted camera's calibration grid.

Coordinates are in millimetres. The line of sharpest focus satisfies
nx*x + ny*y = focus. Its normal has length five, so the signed difference
measures distance in fifths of a millimetre. The score sums fourth powers
of these distances to give extra weight to points far from the line.
Every row is sampled, with wider spacing between sampled columns.
An empty grid scores zero.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    width = isqrt(n - 1) + 1 if n else 0
    height = (n + width - 1) // width if width else 0
    pitch = rng.randint(2, 6)
    nx, ny = rng.choice(((3, -4), (4, -3), (3, 4), (4, 3)))
    focus = rng.randint(-10, 10)
    left = -(width // 2) * pitch
    right = left + width * pitch
    bottom = -(height // 2)
    top = bottom + height
    return left, right, pitch, bottom, top, nx, ny, focus


def total(left, right, pitch, bottom, top, nx, ny, focus):
    score = 0
    for x in range(left, right, pitch):
        for y in range(bottom, top):
            distance = nx * x + ny * y - focus
            score += (distance ** 2) ** 2
    return score


def check(left, right, pitch, bottom, top, nx, ny, focus):
    # Expand (u + v)^4. Each mixed term factors into two one-axis sums.
    columns = range(left, right, pitch)
    rows = range(bottom, top)
    score = 0
    for k, coefficient in enumerate((1, 4, 6, 4, 1)):
        horizontal = sum((nx * x - focus) ** k for x in columns)
        vertical = sum((ny * y) ** (4 - k) for y in rows)
        score += coefficient * horizontal * vertical
    return score
