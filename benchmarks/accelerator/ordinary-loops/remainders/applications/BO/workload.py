"""Count days a community pool can accept bookings.

The pool closes for maintenance on one day of each weekly or fortnightly
cycle. Day zero starts a cycle. The n-day window starts at start_day,
which can be negative. closed_day is the zero-based slot in each cycle.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    period = rng.choice((7, 14))
    start_day = rng.randint(-21, 21)
    closed_day = rng.randrange(period)
    return n, start_day, period, closed_day


def total(n, start_day, period, closed_day):
    return sum(1 for i in range(n) if (i + start_day) % period != closed_day)


def check(n, start_day, period, closed_day):
    # Closure k occurs on closed_day + k * period. Find the last closure
    # strictly before each boundary of the booking window.
    before_start = (start_day - 1 - closed_day) // period
    before_end = (start_day + n - 1 - closed_day) // period
    return n - (before_end - before_start)
