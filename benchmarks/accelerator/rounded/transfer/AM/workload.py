"""Score a rotation pivot at the origin of an oblique drafting grid.

For a fixed rotation angle, total squared motion is proportional to the
sum of squared pixel distances from the pivot. A right-to-left stroke
uses one point per column. Rounding a fractional row down changes both
screen coordinates, including when the ideal row is negative.
"""

from math import isqrt
import random


def generate(seed, n):
    rng = random.Random(seed)
    right = rng.randint(5, 64)
    pitch = rng.randint(6, 14)
    shift = rng.randint(1, 4)
    height = rng.randint(4, 13)

    # Fixed-point row coordinates. An odd drop uses the full precision.
    d = rng.choice((1024, 2048, 4096, 8192))
    a = -(2 * rng.randrange(d // 8, 3 * d // 8) + 1)
    b = rng.randrange(3 * d, 46 * d)

    # Each grid row starts shift pixels farther right than the one below.
    # The screen point is (start - pitch*x + shift*y, height*y).
    start = pitch * right
    c = (start * start, -2 * start * pitch, 2 * start * shift,
         pitch * pitch, -2 * pitch * shift, shift * shift + height * height,
         0, 0, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    pitch = isqrt(c[3])
    right = -c[1] // (2 * c[3])
    shift = -c[4] // (2 * pitch)
    height = isqrt(c[5] - shift * shift)
    total = 0
    for x in range(n):
        row = (a * x + b) // d
        horizontal = (right - x) * pitch + row * shift
        vertical = row * height
        total += horizontal * horizontal + vertical * vertical
    return total
