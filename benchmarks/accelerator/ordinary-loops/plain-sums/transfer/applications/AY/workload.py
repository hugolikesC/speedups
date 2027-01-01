"""Count whole minutes when two machines are both under maintenance.

Both windows open at minute zero and repeat at their own fixed periods.
Periods and durations are whole minutes, with each duration at most its
period. A window includes its opening minute and excludes its closing
minute. The observation ends at the start of minute n.
"""

from math import lcm
from random import Random


def generate(seed, n):
    rng = Random(seed)
    period_a = rng.randint(20, 120)
    period_b = rng.randint(20, 120)
    duration_a = rng.randint(1, 15)
    duration_b = rng.randint(1, 15)
    return n, period_a, duration_a, period_b, duration_b


def total(n, period_a, duration_a, period_b, duration_b):
    # Visit only the less frequent windows. Count the other machine's
    # maintenance minutes between each pair of endpoints by subtraction.
    if period_a < period_b:
        period_a, period_b = period_b, period_a
        duration_a, duration_b = duration_b, duration_a

    def minutes_b_before(t):
        periods, extra = divmod(t, period_b)
        return periods * duration_b + min(extra, duration_b)

    def overlap_until(stop):
        shared = 0
        for start in range(0, stop, period_a):
            end = min(start + duration_a, stop)
            shared += minutes_b_before(end) - minutes_b_before(start)
        return shared

    # Both windows restart together at each common period.
    cycle = lcm(period_a, period_b)
    if n < cycle:
        return overlap_until(n)
    whole, tail = divmod(n, cycle)
    return whole * overlap_until(cycle) + overlap_until(tail)


def check(n, period_a, duration_a, period_b, duration_b):
    return sum(
        minute % period_a < duration_a and minute % period_b < duration_b
        for minute in range(n)
    )
