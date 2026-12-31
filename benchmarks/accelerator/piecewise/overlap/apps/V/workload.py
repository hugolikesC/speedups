"""Weekend ferry ticket revenue in whole dollars, ordered by departure."""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    # A tour operator books a block of larger parties.
    first = rng.randint(1, n // 4)
    last = rng.randint(n // 2, 5 * n // 8)
    group = rng.randint(3, 5)
    regular = rng.randint(1, 2)
    riders = ("if", "<=", 1, -first - last, first * last, group, regular)

    # Peak sailings begin partway through the block and finish after it.
    start = rng.randint(n // 4 + 1, n // 2)
    end = rng.randint(5 * n // 8 + 1, n - 2)
    base = rng.randint(6, 12)
    peak = base + rng.randint(1, 4)
    fare = ("if", "<=", 1, -start - end, start * end, peak, base)
    return n, ("*", riders, fare)


def _window(rule):
    # The roots are the first and last bookings charged at the inside rate.
    _, _, _, b, c, inside, outside = rule
    gap = isqrt(b * b - 4 * c)
    return (-b - gap) // 2, (-b + gap) // 2, inside, outside


def direct(n, expr):
    first, last, group, regular = _window(expr[1])
    start, end, peak, base = _window(expr[2])
    revenue = 0
    for booking in range(n):
        passengers = group if first <= booking <= last else regular
        ticket = peak if start <= booking <= end else base
        revenue += passengers * ticket
    return revenue
