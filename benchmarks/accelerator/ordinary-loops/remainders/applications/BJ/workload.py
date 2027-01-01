"""Count staff minutes spent checking a machine over n operating shifts.

A full inspection replaces the quick check every few shifts. The first
shift is numbered zero. The parameter first_due is the number of shifts
until the first full inspection, so zero means it is due immediately.
Both durations include all work for that shift.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    interval = rng.choice((3, 4, 5, 7, 8, 10, 14))
    first_due = rng.randrange(interval)
    quick_minutes = rng.randint(3, 8)
    full_minutes = 5 * rng.randint(4, 10)
    return n, interval, first_due, quick_minutes, full_minutes


def total(n, interval, first_due, quick_minutes, full_minutes):
    total = 0
    for i in range(n):
        if (i - first_due) % interval == 0:
            total += full_minutes
        else:
            total += quick_minutes
    return total


def check(n, interval, first_due, quick_minutes, full_minutes):
    """Budget quick checks first, then add extra time only on due shifts."""
    minutes = n * quick_minutes
    for _ in range(first_due, n, interval):
        minutes += full_minutes - quick_minutes
    return minutes
