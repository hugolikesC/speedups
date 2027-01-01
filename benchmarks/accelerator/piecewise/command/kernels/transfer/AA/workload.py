"""Scheduled litres delivered by two pumps filling a storage reservoir.

The main pump ramps up to a fixed hourly target. The smaller pump runs at
one setting. Each stops for a separate service window while the other runs.
The schedule assumes enough storage and ignores losses.
"""

from math import isqrt
from random import Random


def _service(first, hours, flow):
    # Both the first and last service hours are offline, even if identical.
    last = first + hours - 1
    return ("if", "<=", 1, -first - last, first * last, 0, flow)


def generate(seed, n):
    rng = Random(seed)
    initial = 1000 * rng.randint(15, 25)
    increase = 250 * rng.randint(2, 6)
    ramp = rng.randint(2, min(12, n // 2))
    target = initial + increase * ramp
    # The controller tracks elapsed schedule hours, including service time.
    ramping = ("+", initial, ("*", increase, "x"))
    main = ("if", "<", 0, 1, -ramp, ramping, target)
    auxiliary = 500 * rng.randint(16, 26)

    # Stagger maintenance and leave both ends of even a short run online.
    limit = min(6, n // 8)
    first = rng.randint(n // 4, n // 3)
    second = rng.randint(2 * n // 3, 3 * n // 4)
    a = _service(first, rng.randint(1, limit), main)
    b = _service(second, rng.randint(1, limit), auxiliary)
    return n, ("+", a, b)


def _hours(pump):
    _, _, _, b, c, _, flow = pump
    gap = isqrt(b * b - 4 * c)
    return (-b - gap) // 2, (-b + gap) // 2, flow


def direct(n, expr):
    first, last, main = _hours(expr[1])
    stop, finish, auxiliary = _hours(expr[2])
    initial, increase, target = main[5][1], main[5][2][1], main[6]
    litres = 0
    for hour in range(n):
        if not first <= hour <= last:
            litres += min(target, initial + increase * hour)
        if not stop <= hour <= finish:
            litres += auxiliary
    return litres
