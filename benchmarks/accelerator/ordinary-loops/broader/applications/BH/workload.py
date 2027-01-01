"""Score a moving carriage against a reference path at one sample per millisecond.

The carriage starts with signed position errors x0 and y0 in micrometres.
Its velocity differs from the reference by a constant (vx, vy) in micrometres
per millisecond. The score sums squared tracking distances in square
micrometres at times 0 through n - 1. A lower score means closer tracking.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    x0 = rng.randint(-2000, 2000)
    y0 = rng.randint(-2000, 2000)
    vx = rng.randint(-3, 3)
    vy = rng.randint(-3, 3)
    return n, x0, y0, vx, vy


def total(n, x0, y0, vx, vy):
    cost = 0
    for t in range(n):
        dx = x0 + vx * t
        dy = y0 + vy * t
        cost += dx * dx + dy * dy
    return cost


def check(n, x0, y0, vx, vy):
    """Expand the squared distance and sum its constant, linear and quadratic terms."""
    sum_t = n * (n - 1) // 2
    sum_t2 = n * (n - 1) * (2 * n - 1) // 6
    return (
        n * (x0**2 + y0**2)
        + 2 * (x0 * vx + y0 * vy) * sum_t
        + (vx**2 + vy**2) * sum_t2
    )
