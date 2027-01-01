"""Budget paired storage while a fabric mill waits to restart.

Two suppliers build up stock of facing and backing fabric. Each sends
one bulk load per cycle, on alternating delivery days. A supplier's age
counts days since its contract started, with the first load after one
cycle. The warehouse offers paired storage only on days when both load
counts agree. Its daily price in cents per pair rises from day zero.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    cycle = rng.randint(4, 8)
    gap = rng.randint((cycle + 2) // 3, 2 * cycle // 3)
    facing_age = cycle + rng.randrange(cycle)
    backing_age = facing_age + gap
    if rng.randrange(2):
        facing_age, backing_age = backing_age, facing_age
    opening_cents = rng.randint(75, 185)
    daily_rise = rng.randint(1, 4)
    return n, cycle, facing_age, backing_age, opening_cents, daily_rise


def total(n, cycle, facing_age, backing_age, opening_cents, daily_rise):
    charge = 0
    for day in range(n):
        if (day + facing_age) // cycle == (day + backing_age) // cycle:
            charge += ((day + facing_age) // cycle) * (opening_cents + day * daily_rise)
    return charge


def check(n, cycle, facing_age, backing_age, opening_cents, daily_rise):
    # A run of matching counts starts with the later delivery of a pair
    # and ends just before the earlier delivery of the next pair.
    younger = min(facing_age, backing_age)
    older = max(facing_age, backing_age)
    first_count = older // cycle
    last_count = (younger + n - 1) // cycle
    charge = 0
    for pairs in range(first_count, last_count + 1):
        start = max(0, pairs * cycle - younger)
        stop = min(n, (pairs + 1) * cycle - older)
        if start < stop:
            days = stop - start
            day_sum = days * (start + stop - 1) // 2
            charge += pairs * (days * opening_cents + daily_rise * day_sum)
    return charge
