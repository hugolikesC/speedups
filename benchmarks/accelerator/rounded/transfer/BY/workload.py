"""Crowding cost across demand forecasts for a station transfer hall.

Count waiting time over five minutes. Each complete group of average
waiting passengers earns one bench. A partial group earns no extra seats.
The cost is squared average standing occupancy, scaled by 300 squared
to keep the calculation in integer passenger-seconds squared.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Forecast x adds x connecting riders to the existing waiting load.
    seconds_per_rider = rng.randint(145, 260)
    initial = rng.randint(180, 510)
    group = rng.randint(4, 8)
    seats = rng.randint(2, 3)
    threshold = 300 * group
    capacity = 300 * seats

    # Each bench serves fewer people than the group that qualifies for
    # it. Its full capacity can be deducted without a negative balance.
    a, b = seconds_per_rider, initial
    c = (b * b, 2 * a * b, -2 * b * capacity, a * a, -2 * a * capacity,
         capacity * capacity, 0, 0, 0, 0)
    return n, a, b, threshold, c


def direct(n, a, b, d, c):
    bench_seconds = isqrt(c[5])
    total = 0
    for riders in range(n):
        waiting = b + a * riders
        benches = waiting // d
        standing = waiting - benches * bench_seconds
        total += standing * standing
    return total
