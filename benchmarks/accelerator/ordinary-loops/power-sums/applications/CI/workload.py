"""Score a rectangular patch in a synthetic lens calibration image.

Pixel coordinates are signed offsets from the optical axis. A simple lens
model displaces a pixel radially by a coefficient times its distance cubed.
The patch score sums the sixth powers of those distances, in pixels to the
sixth power. Multiplying by the squared coefficient gives the total squared
displacement in square pixels.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    width = isqrt(n)
    height = (n + width // 2) // width if width else 0
    x0 = rng.randint(-48, 48)
    y0 = rng.randint(-48, 48)
    return x0, x0 + width, y0, y0 + height


def total(x0, x1, y0, y1):
    return sum(
        (x**2 + y**2)**3
        for x in range(x0, x1)
        for y in range(y0, y1)
    )


def _prefix(t):
    # Each polynomial increases by t**2, t**4 or t**6 from t to t+1.
    # Taking endpoint differences therefore works across zero as well.
    p = t * (t - 1)
    q = p * (2 * t - 1)
    return q // 6, q * (3 * p - 1) // 30, q * (3 * p * p - 3 * p + 1) // 42


def _moments(start, stop):
    return tuple(b - a for a, b in zip(_prefix(start), _prefix(stop)))


def check(x0, x1, y0, y1):
    # Expand the cube. Each mixed term factors into two axis sums.
    x2, x4, x6 = _moments(x0, x1)
    y2, y4, y6 = _moments(y0, y1)
    return (y1 - y0) * x6 + 3 * x4 * y2 + 3 * x2 * y4 + (x1 - x0) * y6
