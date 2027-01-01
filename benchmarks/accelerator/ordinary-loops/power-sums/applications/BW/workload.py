"""Sum the mixed terms of a cubic surface correction on a scanner grid.

The scanner reports absolute stage positions in encoder ticks. The scan runs
rightward at positive x and down through negative y. The two integer weights
apply to x squared times y and x times y squared. Their signed sum over all
samples is in cubic ticks, before conversion to height. An empty scan gives 0.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    width = isqrt(n)
    height = (n + width // 2) // width if width else 0
    x0 = rng.randint(10**8, 10**13)
    y0 = -rng.randint(10**8, 10**13)
    dx = rng.randint(2, 24)
    dy = -rng.randint(2, 24)
    x_stop = x0 + width * dx
    y_stop = y0 + height * dy
    xxy = rng.randint(1, 9)
    xyy = rng.randint(1, 9)
    return x0, x_stop, dx, y0, y_stop, dy, xxy, xyy


def total(x0, x_stop, dx, y0, y_stop, dy, xxy, xyy):
    correction = 0
    for x in range(x0, x_stop, dx):
        for y in range(y0, y_stop, dy):
            correction += xxy * x**2 * y + xyy * x * y**2
    return correction


def check(x0, x_stop, dx, y0, y_stop, dy, xxy, xyy):
    def moments(start, stop, step):
        # Expand start + k*step and its square for k from 0 through count-1.
        count = len(range(start, stop, step))
        sum_k = count * (count - 1) // 2
        sum_k2 = count * (count - 1) * (2 * count - 1) // 6
        linear = count * start + step * sum_k
        square = count * start**2 + 2 * start * step * sum_k + step**2 * sum_k2
        return linear, square

    # Each x occurs with every y, so the two coordinate sums separate.
    sx, sx2 = moments(x0, x_stop, dx)
    sy, sy2 = moments(y0, y_stop, dy)
    return xxy * sx2 * sy + xyy * sx * sy2
