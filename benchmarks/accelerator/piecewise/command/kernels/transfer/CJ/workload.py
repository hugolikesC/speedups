"""Hillside runoff delivered to a tank above or below a storm target.

Equal strips run downhill to a collector along the foot of the slope.
Positive totals mean surplus water. Divide by 1000000 * n * n for litres.
"""

from math import isqrt
from random import Random


def _constant(n):
    """Represent the strip count using bounded integer leaves."""
    if n <= 1000000:
        return n
    high, low = divmod(n, 1000000)
    return ("+", ("*", 1000000, _constant(high)), low)


def generate(seed, n):
    rng = Random(seed)
    area = 10 * rng.randint(20, 140)  # square metres of horizontal area
    rain = rng.randint(8, 55)         # millimetres, or litres per square metre
    count = _constant(n)

    # A paved apron sends more water into the collector than grass does.
    # Both runoff and conveyance rates are in parts per thousand.
    first = n * rng.randint(13, 30) // 100
    last = n * rng.randint(64, 86) // 100
    paved, grass = rng.randint(800, 940), rng.randint(240, 380)
    runoff = ("if", "<=", 1, -first - last, first * last, paved, grass)

    # Measure the lateral trip from each strip midpoint to the outlet
    # in percentage points of slope width, multiplied by n.
    outlet = rng.randint(30, 70)
    midpoint = ("+", ("*", 100, "x"), 50)
    tank = ("*", outlet, count)
    travel = ("if", "<", 0, 100, 50 - outlet * n,
              ("-", tank, midpoint), ("-", midpoint, tank))
    peak, loss = rng.randint(950, 990), rng.randint(2, 5)
    delivered = ("-", ("*", peak, count), ("*", loss, travel))
    target = 1000 * rng.randint(400, 475)  # parts per million of rainfall
    margin = ("-", ("*", runoff, delivered), ("*", target, count))
    return n, ("*", area * rain, margin)


def direct(n, expr):
    _, litres, margin = expr
    _, captured, goal = margin
    _, surface, conveyance = captured
    _, _, _, b, c, paved, grass = surface
    span = isqrt(b * b - 4 * c)
    first, last = (-b - span) // 2, (-b + span) // 2
    _, base, penalty = conveyance
    _, loss, travel = penalty
    outlet = (50 - travel[4]) // n

    total = 0
    for x in range(n):
        rate = paved if first <= x <= last else grass
        distance = abs(50 * (2 * x + 1) - outlet * n)
        retained = base[1] * n - loss * distance
        total += litres * (rate * retained - goal[1] * n)
    return total
